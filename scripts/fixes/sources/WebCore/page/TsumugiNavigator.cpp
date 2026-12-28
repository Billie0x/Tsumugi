#include "config.h"

#include "JSNavigator.h"
#include "JSWorkerNavigator.h"
#include "Navigator.h"
#include "ScriptExecutionContext.h"
#include "SecurityOrigin.h"
#include "WorkerNavigator.h"
#include <JavaScriptCore/JSCInlines.h>

// In Tsumugi's support library. NULL means that WebKit's own answer stays.
extern "C" {
CFStringRef TsumugiCopyAppVersion(CFStringRef website, CFStringRef userAgent);
CFStringRef TsumugiCopyPlatform(CFStringRef website, CFStringRef userAgent);
CFStringRef TsumugiCopyVendor(CFStringRef website, CFStringRef userAgent);
}

namespace WebCore {
using namespace JSC;

enum class NavigatorValue : uint8_t { AppVersion, Platform, Vendor };

static RetainPtr<CFStringRef> chosenText(NavigatorValue value, CFStringRef website, CFStringRef userAgent)
{
    switch (value) {
    case NavigatorValue::AppVersion:
        return adoptCF(TsumugiCopyAppVersion(website, userAgent));
    case NavigatorValue::Platform:
        return adoptCF(TsumugiCopyPlatform(website, userAgent));
    case NavigatorValue::Vendor:
        return adoptCF(TsumugiCopyVendor(website, userAgent));
    }
}

// The address of the whole page decides, also for its frames and workers.
static JSValue chosenValue(NavigatorValue value, JSGlobalObject& globalObject, NavigatorBase& navigator, JSValue original)
{
    RefPtr context = navigator.scriptExecutionContext();
    if (!context)
        return original;

    auto website = context->topOrigin().host().createCFString();
    auto text = chosenText(value, website.get(), navigator.userAgent().createCFString().get());
    return text ? jsString(globalObject.vm(), String { text.get() }) : original;
}

template<typename NavigatorObject>
static EncodedJSValue chosenValue(NavigatorValue value, JSGlobalObject* globalObject, EncodedJSValue thisValue, EncodedJSValue original)
{
    auto* navigator = jsDynamicCast<NavigatorObject*>(JSValue::decode(thisValue));
    if (!navigator)
        return original;

    return JSValue::encode(chosenValue(value, *globalObject, navigator->wrapped(), JSValue::decode(original)));
}

EncodedJSValue originalAppVersion(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__TsumugiOriginal__ZN7WebCoreL22jsNavigator_appVersionEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");
__attribute__((visibility("default"))) EncodedJSValue appVersion(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__ZN7WebCoreL22jsNavigator_appVersionEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");

EncodedJSValue appVersion(JSGlobalObject* globalObject, EncodedJSValue thisValue, PropertyName name)
{
    return chosenValue<JSNavigator>(NavigatorValue::AppVersion, globalObject, thisValue, originalAppVersion(globalObject, thisValue, name));
}

EncodedJSValue originalPlatform(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__TsumugiOriginal__ZN7WebCoreL20jsNavigator_platformEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");
__attribute__((visibility("default"))) EncodedJSValue platform(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__ZN7WebCoreL20jsNavigator_platformEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");

EncodedJSValue platform(JSGlobalObject* globalObject, EncodedJSValue thisValue, PropertyName name)
{
    return chosenValue<JSNavigator>(NavigatorValue::Platform, globalObject, thisValue, originalPlatform(globalObject, thisValue, name));
}

JSValue originalVendor(JSGlobalObject&, JSNavigator&) asm("__TsumugiOriginal__ZN7WebCoreL24jsNavigator_vendorGetterERN3JSC14JSGlobalObjectERNS_11JSNavigatorE");
__attribute__((visibility("default"))) JSValue vendor(JSGlobalObject&, JSNavigator&) asm("__ZN7WebCoreL24jsNavigator_vendorGetterERN3JSC14JSGlobalObjectERNS_11JSNavigatorE");

JSValue vendor(JSGlobalObject& globalObject, JSNavigator& navigator)
{
    return chosenValue(NavigatorValue::Vendor, globalObject, navigator.wrapped(), originalVendor(globalObject, navigator));
}

EncodedJSValue originalWorkerAppVersion(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__TsumugiOriginal__ZN7WebCoreL28jsWorkerNavigator_appVersionEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");
__attribute__((visibility("default"))) EncodedJSValue workerAppVersion(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__ZN7WebCoreL28jsWorkerNavigator_appVersionEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");

EncodedJSValue workerAppVersion(JSGlobalObject* globalObject, EncodedJSValue thisValue, PropertyName name)
{
    return chosenValue<JSWorkerNavigator>(NavigatorValue::AppVersion, globalObject, thisValue, originalWorkerAppVersion(globalObject, thisValue, name));
}

EncodedJSValue originalWorkerPlatform(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__TsumugiOriginal__ZN7WebCoreL26jsWorkerNavigator_platformEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");
__attribute__((visibility("default"))) EncodedJSValue workerPlatform(JSGlobalObject*, EncodedJSValue, PropertyName) asm("__ZN7WebCoreL26jsWorkerNavigator_platformEPN3JSC14JSGlobalObjectExNS0_12PropertyNameE");

EncodedJSValue workerPlatform(JSGlobalObject* globalObject, EncodedJSValue thisValue, PropertyName name)
{
    return chosenValue<JSWorkerNavigator>(NavigatorValue::Platform, globalObject, thisValue, originalWorkerPlatform(globalObject, thisValue, name));
}

} // namespace WebCore
