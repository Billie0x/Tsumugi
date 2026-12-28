#include "config.h"

#include "APINavigation.h"
#include "APIPageConfiguration.h"
#include "APIWebsitePolicies.h"
#include "PageLoadState.h"
#include "ProvisionalPageProxy.h"
#include "RemoteWorkerType.h"
#include "SuspendedPageProxy.h"
#include "WebBackForwardCache.h"
#include "WebBackForwardList.h"
#include "WebFrameProxy.h"
#include "WebPageProxy.h"
#include "WebProcessCache.h"
#include "WebProcessPool.h"
#include "WebProcessProxy.h"
#include "WebsiteDataStore.h"
#include <WebCore/RegistrableDomain.h>
#include <wtf/RunLoop.h>
#include <wtf/SetForScope.h>
#include <wtf/WeakHashMap.h>

// These are in Tsumugi's support library, which reads the settings.
extern "C" {
unsigned TsumugiPermissionsForWebsite(CFStringRef website, bool secure);
unsigned TsumugiPermissionsForDomain(CFStringRef domain, bool secure);
unsigned TsumugiStandardPermissions();
unsigned TsumugiPermissionsForEveryWebsite();
CFStringRef TsumugiCopyUserAgentForWebsite(CFStringRef website);
CFStringRef TsumugiCopyIdentityForWebsite(CFStringRef website);
void TsumugiWatchSettings(void (*changed)());
}

namespace WebKit {
using namespace WebCore;

using NavigationHandler = CompletionHandler<void(Ref<WebProcessProxy>&&, SuspendedPageProxy*, ASCIILiteral)>;

// The two lowest bits are the JIT: off, basic, full, full with WebAssembly. The others allow one thing each.
static constexpr unsigned compilerPermission = 3;

static bool isStrictEnough(unsigned permissions, unsigned limit)
{
    return (permissions & compilerPermission) <= (limit & compilerPermission) && !(permissions & ~limit & ~compilerPermission);
}

// What a process may do is settled before it starts. Nothing here ever changes it afterwards.
static WeakHashMap<WebProcessProxy, unsigned>& startedPermissions()
{
    static NeverDestroyed<WeakHashMap<WebProcessProxy, unsigned>> permissions;
    return permissions;
}

static unsigned permissionsOf(WebProcessProxy& process)
{
    auto found = startedPermissions().find(process);
    return found == startedPermissions().end() ? std::numeric_limits<unsigned>::max() : found->value;
}

// Set while a process is chosen or started for something whose permissions are known.
static std::optional<unsigned>& wantedPermissions()
{
    static NeverDestroyed<std::optional<unsigned>> wanted;
    return wanted;
}

struct PageRecord {
    unsigned settings { 0 };
    String identity;
    bool canReload { false };
};

static WeakHashMap<WebPageProxy, PageRecord>& pageRecords()
{
    static NeverDestroyed<WeakHashMap<WebPageProxy, PageRecord>> records;
    return records;
}

static unsigned& settingsCount()
{
    static unsigned count = 1;
    return count;
}

static String userAgentFor(const WebPageProxy& page, const URL& url)
{
    if (!page.customUserAgent().isEmpty() || !url.protocolIsInHTTPFamily())
        return { };

    return adoptCF(TsumugiCopyUserAgentForWebsite(url.host().toString().createCFString().get())).get();
}

// The user agent and everything else that scripts are told about the browser. Only good for noticing a change.
static String identityFor(const URL& url)
{
    if (!url.protocolIsInHTTPFamily())
        return { };

    return adoptCF(TsumugiCopyIdentityForWebsite(url.host().toString().createCFString().get())).get();
}

enum class IsFromServer : bool { No, Yes };

static unsigned permissionsFor(const WebPageProxy& page, const URL& url, IsFromServer isFromServer, bool isFromPage, WebProcessProxy& current)
{
    // Then frames of other websites get processes of their own, and nothing here says for which website.
    if (page.preferences().siteIsolationEnabled())
        return TsumugiPermissionsForEveryWebsite();

    URL site = url.protocolIsBlob() ? URL { url.path().toString() } : url;
    if (site.protocolIsInHTTPFamily())
        return TsumugiPermissionsForWebsite(site.host().toString().createCFString().get(), isFromServer == IsFromServer::Yes && site.protocolIs("https"_s));

    // Such a page has no address of its own and belongs to the one that opened it.
    unsigned permissions = permissionsOf(current);
    bool belongsToPage = url.isEmpty() || url.protocolIsAbout() || url.protocolIsBlob();
    if (isFromPage && belongsToPage && startedPermissions().contains(current))
        return permissions;

    return TsumugiStandardPermissions();
}

static void refreshPage(WebPageProxy& page)
{
    auto found = pageRecords().find(page);
    if (found == pageRecords().end() || found->value.settings == settingsCount() || page.isClosed() || !page.isViewVisible())
        return;

    found->value.settings = settingsCount();
    URL url { page.pageLoadState().url() };
    if (!url.protocolIsInHTTPFamily() || !found->value.canReload)
        return;

    // Loading a page that came from a form again would send the form again.
    RefPtr item = page.backForwardList().currentItem();
    if (item && item->pageState().mainFrameState.httpBody)
        return;

    if (permissionsFor(page, url, IsFromServer::Yes, false, page.process()) != permissionsOf(page.process()) || identityFor(url) != found->value.identity)
        page.reload({ });
}

static void settingsChanged()
{
    ++settingsCount();

    for (Ref pool : WebProcessPool::allProcessPools()) {
        pool->backForwardCache().clear();
        pool->webProcessCache().clear();
        pool->terminateServiceWorkers();

        for (Ref process : copyToVector(pool->processes())) {
            if (process->isPrewarmed() && permissionsOf(process) != TsumugiStandardPermissions()) {
                process->shutDown();
                continue;
            }

            for (Ref page : process->pages())
                refreshPage(page);
        }
    }
}

void originalGetLaunchOptions(WebProcessProxy&, ProcessLauncher::LaunchOptions&) asm("__TsumugiOriginal__ZN6WebKit15WebProcessProxy16getLaunchOptionsERNS_15ProcessLauncher13LaunchOptionsE");
__attribute__((visibility("default"))) void getLaunchOptions(WebProcessProxy&, ProcessLauncher::LaunchOptions&) asm("__ZN6WebKit15WebProcessProxy16getLaunchOptionsERNS_15ProcessLauncher13LaunchOptionsE");

void getLaunchOptions(WebProcessProxy& process, ProcessLauncher::LaunchOptions& options)
{
    originalGetLaunchOptions(process, options);

    unsigned permissions = wantedPermissions().value_or(TsumugiStandardPermissions());
    startedPermissions().set(process, permissions);
    options.extraInitializationData.add("tsumugi-permissions"_s, String::number(permissions));

    TsumugiWatchSettings(settingsChanged);
}

RefPtr<WebProcessProxy> originalFindReusableSuspendedPageProcess(WebProcessPool&, const RegistrableDomain&, WebsiteDataStore&, WebProcessProxy::LockdownMode, const API::PageConfiguration&) asm("__TsumugiOriginal__ZN6WebKit18SuspendedPageProxy32findReusableSuspendedPageProcessERNS_14WebProcessPoolERKN7WebCore17RegistrableDomainERNS_16WebsiteDataStoreENS_15WebProcessProxy12LockdownModeERKN3API17PageConfigurationE");
__attribute__((visibility("default"))) RefPtr<WebProcessProxy> findReusableSuspendedPageProcess(WebProcessPool&, const RegistrableDomain&, WebsiteDataStore&, WebProcessProxy::LockdownMode, const API::PageConfiguration&) asm("__ZN6WebKit18SuspendedPageProxy32findReusableSuspendedPageProcessERNS_14WebProcessPoolERKN7WebCore17RegistrableDomainERNS_16WebsiteDataStoreENS_15WebProcessProxy12LockdownModeERKN3API17PageConfigurationE");

RefPtr<WebProcessProxy> findReusableSuspendedPageProcess(WebProcessPool& pool, const RegistrableDomain& domain, WebsiteDataStore& dataStore, WebProcessProxy::LockdownMode lockdownMode, const API::PageConfiguration& configuration)
{
    RefPtr process = originalFindReusableSuspendedPageProcess(pool, domain, dataStore, lockdownMode, configuration);
    if (process && wantedPermissions() && permissionsOf(*process) != *wantedPermissions())
        return nullptr;

    return process;
}

Ref<WebProcessProxy> createNewWebProcess(WebProcessPool&, WebsiteDataStore*, WebProcessProxy::LockdownMode, WebProcessProxy::IsPrewarmed, CrossOriginMode) asm("__ZN6WebKit14WebProcessPool19createNewWebProcessEPNS_16WebsiteDataStoreENS_15WebProcessProxy12LockdownModeENS3_11IsPrewarmedEN7WebCore15CrossOriginModeE");

Ref<WebProcessProxy> originalProcessForRegistrableDomain(WebProcessPool&, WebsiteDataStore&, const RegistrableDomain&, WebProcessProxy::LockdownMode, const API::PageConfiguration&) asm("__TsumugiOriginal__ZN6WebKit14WebProcessPool27processForRegistrableDomainERNS_16WebsiteDataStoreERKN7WebCore17RegistrableDomainENS_15WebProcessProxy12LockdownModeERKN3API17PageConfigurationE");
__attribute__((visibility("default"))) Ref<WebProcessProxy> processForRegistrableDomain(WebProcessPool&, WebsiteDataStore&, const RegistrableDomain&, WebProcessProxy::LockdownMode, const API::PageConfiguration&) asm("__ZN6WebKit14WebProcessPool27processForRegistrableDomainERNS_16WebsiteDataStoreERKN7WebCore17RegistrableDomainENS_15WebProcessProxy12LockdownModeERKN3API17PageConfigurationE");

Ref<WebProcessProxy> processForRegistrableDomain(WebProcessPool& pool, WebsiteDataStore& dataStore, const RegistrableDomain& domain, WebProcessProxy::LockdownMode lockdownMode, const API::PageConfiguration& configuration)
{
    // Without an address, any page of the domain may come next.
    unsigned permissions = wantedPermissions().value_or(domain.isEmpty() ? TsumugiStandardPermissions() : TsumugiPermissionsForDomain(domain.string().createCFString().get(), false));
    SetForScope wanted(wantedPermissions(), permissions);

    for (Ref process : copyToVector(pool.processes())) {
        if (permissionsOf(process) == permissions)
            continue;

        if (process->isPrewarmed())
            process->shutDown();
        else if (process->isInProcessCache() && process->registrableDomain() == domain)
            pool.webProcessCache().removeProcess(process, WebProcessCache::ShouldShutDownProcess::Yes);
    }

    Ref process = originalProcessForRegistrableDomain(pool, dataStore, domain, lockdownMode, configuration);
    if (permissionsOf(process) == permissions)
        return process;

    return createNewWebProcess(pool, &dataStore, lockdownMode, WebProcessProxy::IsPrewarmed::No, CrossOriginMode::Shared);
}

static void setUserAgent(API::Navigation& navigation, const String& userAgent)
{
    if (userAgent.isNull())
        return;

    // The app may use one object for all its pages, so only a copy gets changed.
    Ref policies = navigation.websitePolicies() ? navigation.websitePolicies()->copy() : API::WebsitePolicies::create();
    policies->setCustomUserAgent(userAgent);
    policies->setCustomUserAgentAsSiteSpecificQuirks({ });
    navigation.setWebsitePolicies(WTFMove(policies));
}

// Another window can reach this one, and both have to be in one process for that.
static bool hasRelatedWindow(WebPageProxy& page, const API::Navigation& navigation)
{
    bool isChosenByUser = navigation.isRequestFromClientOrUserInput() && !navigation.substituteData();
    if (navigation.openedByDOMWithOpener() && page.openerFrame() && !isChosenByUser)
        return true;

    return navigation.hasOpenedFrames() && page.hasOpenedPage();
}

static WebProcessProxy* processForHistoryItem(const API::Navigation& navigation)
{
    RefPtr item = navigation.targetItem();
    if (!item)
        return nullptr;

    if (auto* suspendedPage = item->suspendedPage())
        return &suspendedPage->process();

    return WebProcessProxy::processForIdentifier(item->lastProcessIdentifier()).get();
}

void prepareProcessForNavigation(WebProcessPool&, Ref<WebProcessProxy>&&, WebPageProxy&, SuspendedPageProxy*, ASCIILiteral, const RegistrableDomain&, const API::Navigation&, WebProcessProxy::LockdownMode, Ref<WebsiteDataStore>&&, NavigationHandler&&, unsigned) asm("__ZN6WebKit14WebProcessPool27prepareProcessForNavigationEON3WTF3RefINS_15WebProcessProxyENS1_12RawPtrTraitsIS3_EEEERNS_12WebPageProxyEPNS_18SuspendedPageProxyENS1_12ASCIILiteralERKN7WebCore17RegistrableDomainERKN3API10NavigationENS3_12LockdownModeEONS2_INS_16WebsiteDataStoreENS4_ISM_EEEEONS1_17CompletionHandlerIFvS7_SB_SC_EEEj");
void originalProcessForNavigation(WebProcessPool&, WebPageProxy&, WebFrameProxy&, const API::Navigation&, Ref<WebProcessProxy>&&, const URL&, ProcessSwapRequestedByClient, WebProcessProxy::LockdownMode, const FrameInfoData&, Ref<WebsiteDataStore>&&, NavigationHandler&&) asm("__TsumugiOriginal__ZN6WebKit14WebProcessPool20processForNavigationERNS_12WebPageProxyERNS_13WebFrameProxyERKN3API10NavigationEON3WTF3RefINS_15WebProcessProxyENS9_12RawPtrTraitsISB_EEEERKNS9_3URLENS_28ProcessSwapRequestedByClientENSB_12LockdownModeERKNS_13FrameInfoDataEONSA_INS_16WebsiteDataStoreENSC_ISO_EEEEONS9_17CompletionHandlerIFvSF_PNS_18SuspendedPageProxyENS9_12ASCIILiteralEEEE");

// Then WebKit keeps the document and only scrolls, and a new process would lose what the user typed.
static bool staysInDocument(WebPageProxy& page, const API::Navigation& navigation)
{
    auto& request = navigation.currentRequest();
    if (!request.url().hasFragmentIdentifier() || navigation.substituteData() || navigation.targetItem() || navigation.reloadItem())
        return false;

    return equalLettersIgnoringASCIICase(request.httpMethod(), "get"_s) && equalIgnoringFragmentIdentifier(request.url(), URL { page.pageLoadState().url() });
}

struct NavigationDetails {
    Ref<WebProcessPool> pool;
    Ref<WebPageProxy> page;
    Ref<API::Navigation> navigation;
    unsigned permissions;
    WebProcessProxy::LockdownMode lockdownMode;
    Ref<WebsiteDataStore> dataStore;
};

// Whatever was chosen, a page never gets a process that may do more than the page.
static NavigationHandler checkProcess(NavigationDetails&& details, NavigationHandler&& completionHandler)
{
    return [details = WTFMove(details), completionHandler = WTFMove(completionHandler)](Ref<WebProcessProxy>&& process, SuspendedPageProxy* suspendedPage, ASCIILiteral reason) mutable {
        if (isStrictEnough(permissionsOf(process), details.permissions))
            return completionHandler(WTFMove(process), suspendedPage, reason);

        SetForScope wanted(wantedPermissions(), details.permissions);
        RegistrableDomain domain { details.navigation->currentRequest().url() };
        Ref stricter = createNewWebProcess(details.pool, details.dataStore.ptr(), details.lockdownMode, WebProcessProxy::IsPrewarmed::No, CrossOriginMode::Shared);
        stricter->addAllowedFirstPartyForCookies(domain);

        // The last number says that no other process may take over if this one ends early.
        static constexpr unsigned maximumNumberOfAttempts = 3;
        Ref dataStore = details.dataStore;
        prepareProcessForNavigation(details.pool, WTFMove(stricter), details.page, nullptr, "Process swap due to stricter permissions"_s, domain, details.navigation, details.lockdownMode, WTFMove(dataStore), WTFMove(completionHandler), maximumNumberOfAttempts);
    };
}

// Every navigation of a whole page comes through here, including each redirect.
void processForNavigationWithPermissions(WebProcessPool&, WebPageProxy&, WebFrameProxy&, const API::Navigation&, Ref<WebProcessProxy>&&, const URL&, ProcessSwapRequestedByClient, WebProcessProxy::LockdownMode, const FrameInfoData&, Ref<WebsiteDataStore>&&, NavigationHandler&&) asm("__TsumugiProcessForNavigation");

void processForNavigationWithPermissions(WebProcessPool& pool, WebPageProxy& page, WebFrameProxy& frame, const API::Navigation& navigation, Ref<WebProcessProxy>&& sourceProcess, const URL& sourceURL, ProcessSwapRequestedByClient processSwapRequestedByClient, WebProcessProxy::LockdownMode lockdownMode, const FrameInfoData& frameInfo, Ref<WebsiteDataStore>&& dataStore, NavigationHandler&& completionHandler)
{
    if (!frame.isMainFrame() || staysInDocument(page, navigation))
        return originalProcessForNavigation(pool, page, frame, navigation, WTFMove(sourceProcess), sourceURL, processSwapRequestedByClient, lockdownMode, frameInfo, WTFMove(dataStore), WTFMove(completionHandler));

    auto& request = navigation.currentRequest();
    unsigned current = permissionsOf(sourceProcess);
    auto isFromServer = navigation.substituteData() ? IsFromServer::No : IsFromServer::Yes;
    unsigned permissions = permissionsFor(page, request.url(), isFromServer, !navigation.isRequestFromClientOrUserInput(), sourceProcess);

    setUserAgent(const_cast<API::Navigation&>(navigation), userAgentFor(page, request.url()));
    bool canReload = !navigation.substituteData() && equalLettersIgnoringASCIICase(request.httpMethod(), "get"_s);
    pageRecords().set(page, PageRecord { settingsCount(), identityFor(request.url()), canReload });

    bool mayStay = isStrictEnough(current, permissions) && hasRelatedWindow(page, navigation);
    if (current != permissions && !mayStay) {
        auto* earlier = processForHistoryItem(navigation);
        if (!earlier || permissionsOf(*earlier) != permissions)
            processSwapRequestedByClient = ProcessSwapRequestedByClient::Yes;
    }

    NavigationDetails details { pool, page, const_cast<API::Navigation&>(navigation), permissions, lockdownMode, dataStore.copyRef() };
    SetForScope wanted(wantedPermissions(), permissions);
    originalProcessForNavigation(pool, page, frame, navigation, WTFMove(sourceProcess), sourceURL, processSwapRequestedByClient, lockdownMode, frameInfo, WTFMove(dataStore), checkProcess(WTFMove(details), WTFMove(completionHandler)));
}

void originalTriggerBrowsingContextGroupSwitch(WebPageProxy&, uint64_t, BrowsingContextGroupSwitchDecision, const RegistrableDomain&, NetworkResourceLoadIdentifier, CompletionHandler<void(bool)>&&) asm("__TsumugiOriginal__ZN6WebKit12WebPageProxy46triggerBrowsingContextGroupSwitchForNavigationEyN7WebCore34BrowsingContextGroupSwitchDecisionERKNS1_17RegistrableDomainEN3WTF23ObjectIdentifierGenericINS_33NetworkResourceLoadIdentifierTypeENS6_38ObjectIdentifierMainThreadAccessTraitsEEEONS6_17CompletionHandlerIFvbEEE");
__attribute__((visibility("default"))) void triggerBrowsingContextGroupSwitch(WebPageProxy&, uint64_t, BrowsingContextGroupSwitchDecision, const RegistrableDomain&, NetworkResourceLoadIdentifier, CompletionHandler<void(bool)>&&) asm("__ZN6WebKit12WebPageProxy46triggerBrowsingContextGroupSwitchForNavigationEyN7WebCore34BrowsingContextGroupSwitchDecisionERKNS1_17RegistrableDomainEN3WTF23ObjectIdentifierGenericINS_33NetworkResourceLoadIdentifierTypeENS6_38ObjectIdentifierMainThreadAccessTraitsEEEONS6_17CompletionHandlerIFvbEEE");

// A page whose answer asks for a process of its own. The process it has now was already chosen for its address.
void triggerBrowsingContextGroupSwitch(WebPageProxy& page, uint64_t navigationID, BrowsingContextGroupSwitchDecision decision, const RegistrableDomain& domain, NetworkResourceLoadIdentifier load, CompletionHandler<void(bool)>&& completionHandler)
{
    auto* provisionalPage = page.provisionalPageProxy();
    SetForScope wanted(wantedPermissions(), permissionsOf(provisionalPage ? provisionalPage->process() : page.process()));
    originalTriggerBrowsingContextGroupSwitch(page, navigationID, decision, domain, load, WTFMove(completionHandler));
}

extern bool useSeparateServiceWorkerProcess asm("__ZN6WebKit14WebProcessPool33s_useSeparateServiceWorkerProcessE");

void originalEstablishRemoteWorkerConnection(RemoteWorkerType, RegistrableDomain&&, std::optional<ProcessIdentifier>, std::optional<ScriptExecutionContextIdentifier>, PAL::SessionID, CompletionHandler<void(ProcessIdentifier)>&&) asm("__TsumugiOriginal__ZN6WebKit14WebProcessPool54establishRemoteWorkerContextConnectionToNetworkProcessENS_16RemoteWorkerTypeEON7WebCore17RegistrableDomainENSt3__18optionalIN3WTF23ObjectIdentifierGenericINS2_21ProcessIdentifierTypeENS7_38ObjectIdentifierMainThreadAccessTraitsEEEEENS6_INS2_16ProcessQualifiedINS7_4UUIDEEEEEN3PAL9SessionIDEONS7_17CompletionHandlerIFvSB_EEE");
__attribute__((visibility("default"))) void establishRemoteWorkerConnection(RemoteWorkerType, RegistrableDomain&&, std::optional<ProcessIdentifier>, std::optional<ScriptExecutionContextIdentifier>, PAL::SessionID, CompletionHandler<void(ProcessIdentifier)>&&) asm("__ZN6WebKit14WebProcessPool54establishRemoteWorkerContextConnectionToNetworkProcessENS_16RemoteWorkerTypeEON7WebCore17RegistrableDomainENSt3__18optionalIN3WTF23ObjectIdentifierGenericINS2_21ProcessIdentifierTypeENS7_38ObjectIdentifierMainThreadAccessTraitsEEEEENS6_INS2_16ProcessQualifiedINS7_4UUIDEEEEEN3PAL9SessionIDEONS7_17CompletionHandlerIFvSB_EEE");

// Service workers and shared workers serve every page of a domain, so they get what the strictest of these pages may do. Only https pages can have a service worker.
void establishRemoteWorkerConnection(RemoteWorkerType type, RegistrableDomain&& domain, std::optional<ProcessIdentifier> requestingProcess, std::optional<ScriptExecutionContextIdentifier> serviceWorkerPage, PAL::SessionID session, CompletionHandler<void(ProcessIdentifier)>&& completionHandler)
{
    unsigned permissions = TsumugiPermissionsForDomain(domain.string().createCFString().get(), type == RemoteWorkerType::ServiceWorker);
    bool hasLooserProcess = WTF::anyOf(WebProcessPool::allProcessPools(), [&](auto& pool) {
        return WTF::anyOf(pool->processes(), [&](auto& process) {
            return process->isMatchingRegistrableDomain(domain) && !isStrictEnough(permissionsOf(process), permissions);
        });
    });

    SetForScope wanted(wantedPermissions(), permissions);
    SetForScope separate(useSeparateServiceWorkerProcess, useSeparateServiceWorkerProcess || hasLooserProcess);
    originalEstablishRemoteWorkerConnection(type, WTFMove(domain), requestingProcess, serviceWorkerPage, session, WTFMove(completionHandler));
}

void originalDispatchActivityStateChange(WebPageProxy&) asm("__TsumugiOriginal__ZN6WebKit12WebPageProxy27dispatchActivityStateChangeEv");
__attribute__((visibility("default"))) void dispatchActivityStateChange(WebPageProxy&) asm("__ZN6WebKit12WebPageProxy27dispatchActivityStateChangeEv");

// A page that was hidden while a setting changed loads again when it is shown.
void dispatchActivityStateChange(WebPageProxy& page)
{
    originalDispatchActivityStateChange(page);

    auto found = pageRecords().find(page);
    if (found == pageRecords().end() || found->value.settings == settingsCount() || !page.isViewVisible())
        return;

    RunLoop::main().dispatch([page = WeakPtr { page }] {
        if (RefPtr protectedPage = page.get())
            refreshPage(*protectedPage);
    });
}

} // namespace WebKit
