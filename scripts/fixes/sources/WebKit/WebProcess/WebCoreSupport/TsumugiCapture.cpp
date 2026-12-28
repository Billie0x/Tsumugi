#include "config.h"

#include "UserMediaPermissionRequestManager.h"
#include "WebPage.h"

// The page is only open to the class itself.
#define private public
#include "WebUserMediaClient.h"
#undef private

#include <WebCore/CaptureDeviceWithCapabilities.h>
#include <WebCore/MediaDeviceHashSalts.h>
#include <WebCore/UserMediaRequest.h>

// In Tsumugi's support library. Every process that isn't a page process may do everything.
extern "C" bool TsumugiMay(unsigned permission);

namespace WebKit {
using namespace WebCore;

static constexpr unsigned voicePermission = 8;
static constexpr unsigned videoPermission = 16;

__attribute__((visibility("default"))) void requestAccess(WebUserMediaClient&, UserMediaRequest&) asm("__ZN6WebKit18WebUserMediaClient22requestUserMediaAccessERN7WebCore16UserMediaRequestE");

// Pages get the answer of a device that has no microphone or no camera, and they know how to go on without one.
void requestAccess(WebUserMediaClient& client, UserMediaRequest& request)
{
    bool wantsMicrophone = request.audioConstraints().isValid;
    bool wantsCamera = request.videoConstraints().isValid;

    if ((wantsMicrophone && !TsumugiMay(voicePermission)) || (wantsCamera && !TsumugiMay(videoPermission)))
        return request.deny(MediaAccessDenialReason::NoCaptureDevices);

    client.m_page.userMediaPermissionRequestManager().startUserMediaRequest(request);
}

__attribute__((visibility("default"))) void listDevices(WebUserMediaClient&, Document&, UserMediaClient::EnumerateDevicesCallback&&) asm("__ZN6WebKit18WebUserMediaClient21enumerateMediaDevicesERN7WebCore8DocumentEON3WTF17CompletionHandlerIFvONS4_6VectorINS1_29CaptureDeviceWithCapabilitiesELm0ENS4_15CrashOnOverflowELm16ENS4_10FastMallocEEEONS1_20MediaDeviceHashSaltsEEEE");

void listDevices(WebUserMediaClient& client, Document& document, UserMediaClient::EnumerateDevicesCallback&& completionHandler)
{
    client.m_page.userMediaPermissionRequestManager().enumerateMediaDevices(document, [completionHandler = WTFMove(completionHandler)](Vector<CaptureDeviceWithCapabilities>&& devices, MediaDeviceHashSalts&& salts) mutable {
        devices.removeAllMatching([](auto& device) {
            auto type = device.device.type();
            return (type == CaptureDevice::DeviceType::Microphone && !TsumugiMay(voicePermission)) || (type == CaptureDevice::DeviceType::Camera && !TsumugiMay(videoPermission));
        });
        completionHandler(WTFMove(devices), WTFMove(salts));
    });
}

} // namespace WebKit
