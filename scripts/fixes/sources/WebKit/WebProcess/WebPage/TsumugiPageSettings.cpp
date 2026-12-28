#include "config.h"

#include "WebFrame.h"
#include "WebLocalFrameLoaderClient.h"
#include "WebPage.h"
#include "WebPreferencesKeys.h"
#include "WebPreferencesStore.h"
#include <WebCore/ResourceRequest.h>
#include <WebCore/ResourceResponse.h>
#include <WebCore/Settings.h>
#include <WebCore/WorkerFetchResult.h>
#include <WebCore/WorkerInitializationData.h>
#include <WebCore/WorkerOptions.h>
#include <wtf/SetForScope.h>

// It has a way to set its user agent and none to ask for it.
#define private public
#include "WebSharedWorkerContextManagerConnection.h"
#undef private

// In Tsumugi's support library.
extern "C" {
bool TsumugiMay(unsigned permission);
bool TsumugiMayShowWebsite(CFStringRef website, bool secure);
bool TsumugiKnowsUserAgent(CFStringRef userAgent);
}

namespace WebKit {

static constexpr unsigned webGLPermission = 4;
static constexpr unsigned voicePermission = 8;
static constexpr unsigned videoPermission = 16;

void originalUpdateSettings(const WebPreferencesStore&, WebCore::Settings&) asm("__TsumugiOriginal__ZN6WebKit7WebPage23updateSettingsGeneratedERKNS_19WebPreferencesStoreERN7WebCore8SettingsE");
__attribute__((visibility("default"))) void updateSettings(const WebPreferencesStore&, WebCore::Settings&) asm("__ZN6WebKit7WebPage23updateSettingsGeneratedERKNS_19WebPreferencesStoreERN7WebCore8SettingsE");

// Pages and workers both get their settings here. The app sends them, and this process was started with its own limits.
void updateSettings(const WebPreferencesStore& store, WebCore::Settings& settings)
{
    WebPreferencesStore allowed { { }, store.m_values, store.m_overriddenDefaults };

    if (!TsumugiMay(webGLPermission))
        allowed.setBoolValueForKey(WebPreferencesKey::webGLEnabledKey(), false);
    if (!TsumugiMay(voicePermission))
        allowed.setBoolValueForKey(WebPreferencesKey::speechRecognitionEnabledKey(), false);
    if (!TsumugiMay(voicePermission) && !TsumugiMay(videoPermission))
        allowed.setBoolValueForKey(WebPreferencesKey::peerConnectionEnabledKey(), false);

    originalUpdateSettings(allowed, settings);
}

void originalDecidePolicyForResponse(WebLocalFrameLoaderClient&, const WebCore::ResourceResponse&, const WebCore::ResourceRequest&, WebCore::PolicyCheckIdentifier, const String&, WebCore::FramePolicyFunction&&) asm("__TsumugiOriginal__ZN6WebKit25WebLocalFrameLoaderClient31dispatchDecidePolicyForResponseERKN7WebCore16ResourceResponseERKNS1_15ResourceRequestENS1_16ProcessQualifiedIN3WTF23ObjectIdentifierGenericINS1_25PolicyCheckIdentifierTypeENS9_38ObjectIdentifierMainThreadAccessTraitsEEEEERKNS9_6StringEONS9_8FunctionIFvNS1_12PolicyActionESE_EEE");
__attribute__((visibility("default"))) void decidePolicyForResponse(WebLocalFrameLoaderClient&, const WebCore::ResourceResponse&, const WebCore::ResourceRequest&, WebCore::PolicyCheckIdentifier, const String&, WebCore::FramePolicyFunction&&) asm("__ZN6WebKit25WebLocalFrameLoaderClient31dispatchDecidePolicyForResponseERKN7WebCore16ResourceResponseERKNS1_15ResourceRequestENS1_16ProcessQualifiedIN3WTF23ObjectIdentifierGenericINS1_25PolicyCheckIdentifierTypeENS9_38ObjectIdentifierMainThreadAccessTraitsEEEEERKNS9_6StringEONS9_8FunctionIFvNS1_12PolicyActionESE_EEE");

// The app picks the process for every page. If it ever picks one that may do more than the page, nothing of the page gets loaded.
void decidePolicyForResponse(WebLocalFrameLoaderClient& client, const WebCore::ResourceResponse& response, const WebCore::ResourceRequest& request, WebCore::PolicyCheckIdentifier identifier, const String& downloadAttribute, WebCore::FramePolicyFunction&& function)
{
    auto& url = request.url();
    if (client.webFrame().isMainFrame() && url.protocolIsInHTTPFamily() && !TsumugiMayShowWebsite(url.host().toString().createCFString().get(), url.protocolIs("https"_s)))
        return function(WebCore::PolicyAction::Ignore, identifier);

    originalDecidePolicyForResponse(client, response, request, identifier, downloadAttribute, WTFMove(function));
}

void originalLaunchSharedWorker(WebSharedWorkerContextManagerConnection&, WebCore::ClientOrigin&&, WebCore::SharedWorkerIdentifier, WebCore::WorkerOptions&&, WebCore::WorkerFetchResult&&, WebCore::WorkerInitializationData&&) asm("__TsumugiOriginal__ZN6WebKit39WebSharedWorkerContextManagerConnection18launchSharedWorkerEON7WebCore12ClientOriginEN3WTF23ObjectIdentifierGenericINS1_26SharedWorkerIdentifierTypeENS4_38ObjectIdentifierMainThreadAccessTraitsEEEONS1_13WorkerOptionsEONS1_17WorkerFetchResultEONS1_24WorkerInitializationDataE");
__attribute__((visibility("default"))) void launchSharedWorker(WebSharedWorkerContextManagerConnection&, WebCore::ClientOrigin&&, WebCore::SharedWorkerIdentifier, WebCore::WorkerOptions&&, WebCore::WorkerFetchResult&&, WebCore::WorkerInitializationData&&) asm("__ZN6WebKit39WebSharedWorkerContextManagerConnection18launchSharedWorkerEON7WebCore12ClientOriginEN3WTF23ObjectIdentifierGenericINS1_26SharedWorkerIdentifierTypeENS4_38ObjectIdentifierMainThreadAccessTraitsEEEONS1_13WorkerOptionsEONS1_17WorkerFetchResultEONS1_24WorkerInitializationDataE");

// WebKit gives every shared worker the app's user agent, also when the page that started it got another one.
void launchSharedWorker(WebSharedWorkerContextManagerConnection& connection, WebCore::ClientOrigin&& origin, WebCore::SharedWorkerIdentifier identifier, WebCore::WorkerOptions&& options, WebCore::WorkerFetchResult&& result, WebCore::WorkerInitializationData&& data)
{
    bool isChosenByUser = !data.userAgent.isEmpty() && TsumugiKnowsUserAgent(data.userAgent.createCFString().get());
    SetForScope userAgent(connection.m_userAgent, isChosenByUser ? data.userAgent : connection.m_userAgent);
    originalLaunchSharedWorker(connection, WTFMove(origin), identifier, WTFMove(options), WTFMove(result), WTFMove(data));
}

} // namespace WebKit
