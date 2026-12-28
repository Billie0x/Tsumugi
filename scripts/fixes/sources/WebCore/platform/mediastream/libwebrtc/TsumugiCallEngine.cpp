#include "config.h"

// The parts that make the call engine are only open to the class itself.
#define private public
#define protected public
#include "LibWebRTCProvider.h"
#undef protected
#undef private

#include "LibWebRTCAudioModule.h"
#include "LibWebRTCProviderCocoa.h"
#include "TsumugiSilentFormats.h"

ALLOW_UNUSED_PARAMETERS_BEGIN
ALLOW_COMMA_BEGIN
#include <webrtc/api/create_peerconnection_factory.h>
#include <webrtc/modules/audio_processing/include/audio_processing.h>
#include <webrtc/rtc_base/ref_counted_object.h>
#include <webrtc/rtc_base/task_queue_gcd.h>
ALLOW_UNUSED_PARAMETERS_END
ALLOW_COMMA_END

// In Tsumugi's support library. Every process that isn't a page process may do everything.
extern "C" bool TsumugiMay(unsigned permission);

namespace WebCore {

static constexpr unsigned voicePermission = 8;
static constexpr unsigned videoPermission = 16;

using CallEngine = rtc::scoped_refptr<webrtc::PeerConnectionFactoryInterface>;

CallEngine originalCreateCallEngine(LibWebRTCProvider&, rtc::Thread*, rtc::Thread*) asm("__TsumugiOriginal__ZN7WebCore17LibWebRTCProvider27createPeerConnectionFactoryEPN3rtc6ThreadES3_");
__attribute__((visibility("default"))) CallEngine createCallEngine(LibWebRTCProvider&, rtc::Thread*, rtc::Thread*) asm("__ZN7WebCore17LibWebRTCProvider27createPeerConnectionFactoryEPN3rtc6ThreadES3_");

CallEngine createCallEngine(LibWebRTCProvider& provider, rtc::Thread* networkThread, rtc::Thread* signalingThread)
{
    if (TsumugiMay(voicePermission))
        return originalCreateCallEngine(provider, networkThread, signalingThread);

    provider.willCreatePeerConnectionFactory();

    auto audioModule = rtc::make_ref_counted<LibWebRTCAudioModule>();
    provider.m_audioModule = audioModule.get();

    return webrtc::CreatePeerConnectionFactory(networkThread, signalingThread, signalingThread, WTFMove(audioModule), rtc::make_ref_counted<TsumugiSilentFormats::AudioEncoders>(), rtc::make_ref_counted<TsumugiSilentFormats::AudioDecoders>(), provider.createEncoderFactory(), provider.createDecoderFactory(), nullptr, nullptr, nullptr, nullptr, webrtc::CreateTaskQueueGcdFactory());
}

std::unique_ptr<webrtc::VideoDecoderFactory> originalCreateDecoders(LibWebRTCProviderCocoa&) asm("__TsumugiOriginal__ZN7WebCore22LibWebRTCProviderCocoa20createDecoderFactoryEv");
__attribute__((visibility("default"))) std::unique_ptr<webrtc::VideoDecoderFactory> createDecoders(LibWebRTCProviderCocoa&) asm("__ZN7WebCore22LibWebRTCProviderCocoa20createDecoderFactoryEv");

std::unique_ptr<webrtc::VideoDecoderFactory> createDecoders(LibWebRTCProviderCocoa& provider)
{
    auto factory = originalCreateDecoders(provider);
    if (TsumugiMay(videoPermission))
        return factory;
    return makeUniqueWithoutFastMallocCheck<TsumugiSilentFormats::VideoDecoders>(WTFMove(factory));
}

std::unique_ptr<webrtc::VideoEncoderFactory> originalCreateEncoders(LibWebRTCProviderCocoa&) asm("__TsumugiOriginal__ZN7WebCore22LibWebRTCProviderCocoa20createEncoderFactoryEv");
__attribute__((visibility("default"))) std::unique_ptr<webrtc::VideoEncoderFactory> createEncoders(LibWebRTCProviderCocoa&) asm("__ZN7WebCore22LibWebRTCProviderCocoa20createEncoderFactoryEv");

std::unique_ptr<webrtc::VideoEncoderFactory> createEncoders(LibWebRTCProviderCocoa& provider)
{
    auto factory = originalCreateEncoders(provider);
    if (TsumugiMay(videoPermission))
        return factory;
    return makeUniqueWithoutFastMallocCheck<TsumugiSilentFormats::VideoEncoders>(WTFMove(factory));
}

} // namespace WebCore
