#pragma once

ALLOW_UNUSED_PARAMETERS_BEGIN
ALLOW_COMMA_BEGIN
#include <webrtc/api/audio_codecs/builtin_audio_decoder_factory.h>
#include <webrtc/api/audio_codecs/builtin_audio_encoder_factory.h>
#include <webrtc/api/video_codecs/video_decoder.h>
#include <webrtc/api/video_codecs/video_decoder_factory.h>
#include <webrtc/api/video_codecs/video_encoder.h>
#include <webrtc/api/video_codecs/video_encoder_factory.h>

// Apple's call library keeps these to itself.
#include <webrtc/api/audio_codecs/audio_decoder.cc>
#include <webrtc/api/audio_codecs/audio_encoder.cc>
#include <webrtc/api/video_codecs/video_encoder.cc>
ALLOW_COMMA_END
ALLOW_UNUSED_PARAMETERS_END

// What the call engine gets when voice or video calls are off. The formats are the real ones, because browsers give up on a whole call
// when one part of it has no format they know. Nothing is encoded or decoded, so that part of the call stays silent or black.
namespace WebCore::TsumugiSilentFormats {

class AudioEncoder final : public webrtc::AudioEncoder
{
	public:
	AudioEncoder(int sampleRate, size_t channels)
		: m_sampleRate(sampleRate), m_channels(channels) {
	}

	private:
	int SampleRateHz() const final { return m_sampleRate; }
	size_t NumChannels() const final { return m_channels; }
	size_t Num10MsFramesInNextPacket() const final { return 2; }
	size_t Max10MsFramesInAPacket() const final { return 2; }
	int GetTargetBitrate() const final { return 0; }
	void Reset() final {}
	absl::optional<std::pair<webrtc::TimeDelta, webrtc::TimeDelta>> GetFrameLengthRange() const final { return {{webrtc::TimeDelta::Millis(20), webrtc::TimeDelta::Millis(20)}}; }
	EncodedInfo EncodeImpl(uint32_t, rtc::ArrayView<const int16_t>, rtc::Buffer *) final { return {}; }

	int m_sampleRate;
	size_t m_channels;
};

class AudioEncoders : public webrtc::AudioEncoderFactory
{
	std::vector<webrtc::AudioCodecSpec> GetSupportedEncoders() final { return m_real->GetSupportedEncoders(); }
	absl::optional<webrtc::AudioCodecInfo> QueryAudioEncoder(const webrtc::SdpAudioFormat &format) final { return m_real->QueryAudioEncoder(format); }

	std::unique_ptr<webrtc::AudioEncoder> MakeAudioEncoder(int, const webrtc::SdpAudioFormat &format, absl::optional<webrtc::AudioCodecPairId>) final {
		return makeUniqueWithoutFastMallocCheck<AudioEncoder>(format.clockrate_hz, format.num_channels);
	}

	rtc::scoped_refptr<webrtc::AudioEncoderFactory> m_real{webrtc::CreateBuiltinAudioEncoderFactory()};
};

class AudioDecoder final : public webrtc::AudioDecoder
{
	public:
	AudioDecoder(int sampleRate, size_t channels)
		: m_sampleRate(sampleRate), m_channels(channels) {
	}

	private:
	void Reset() final {}
	int SampleRateHz() const final { return m_sampleRate; }
	size_t Channels() const final { return m_channels; }
	std::vector<ParseResult> ParsePayload(rtc::Buffer &&, uint32_t) final { return {}; }
	int DecodeInternal(const uint8_t *, size_t, int, int16_t *, SpeechType *) final { return -1; }

	int m_sampleRate;
	size_t m_channels;
};

class AudioDecoders : public webrtc::AudioDecoderFactory
{
	std::vector<webrtc::AudioCodecSpec> GetSupportedDecoders() final { return m_real->GetSupportedDecoders(); }
	bool IsSupportedDecoder(const webrtc::SdpAudioFormat &format) final { return m_real->IsSupportedDecoder(format); }

	std::unique_ptr<webrtc::AudioDecoder> MakeAudioDecoder(const webrtc::SdpAudioFormat &format, absl::optional<webrtc::AudioCodecPairId>) final {
		return makeUniqueWithoutFastMallocCheck<AudioDecoder>(format.clockrate_hz, format.num_channels);
	}

	rtc::scoped_refptr<webrtc::AudioDecoderFactory> m_real{webrtc::CreateBuiltinAudioDecoderFactory()};
};

class VideoEncoder final : public webrtc::VideoEncoder
{
	int InitEncode(const webrtc::VideoCodec *, const Settings &) final { return 0; }
	int32_t RegisterEncodeCompleteCallback(webrtc::EncodedImageCallback *) final { return 0; }
	int32_t Release() final { return 0; }
	int32_t Encode(const webrtc::VideoFrame &, const std::vector<webrtc::VideoFrameType> *) final { return 0; }
	void SetRates(const RateControlParameters &) final {}

	EncoderInfo GetEncoderInfo() const final {
		EncoderInfo info;
		info.supports_native_handle = true;
		info.is_hardware_accelerated = false;
		return info;
	}
};

class VideoEncoders final : public webrtc::VideoEncoderFactory
{
	public:
	explicit VideoEncoders(std::unique_ptr<webrtc::VideoEncoderFactory> &&real)
		: m_real(WTFMove(real)) {
	}

	private:
	std::vector<webrtc::SdpVideoFormat> GetSupportedFormats() const final { return m_real->GetSupportedFormats(); }
	CodecSupport QueryCodecSupport(const webrtc::SdpVideoFormat &format, absl::optional<std::string> mode) const final { return m_real->QueryCodecSupport(format, WTFMove(mode)); }
	std::unique_ptr<webrtc::VideoEncoder> CreateVideoEncoder(const webrtc::SdpVideoFormat &) final { return makeUniqueWithoutFastMallocCheck<VideoEncoder>(); }

	std::unique_ptr<webrtc::VideoEncoderFactory> m_real;
};

class VideoDecoder final : public webrtc::VideoDecoder
{
	bool Configure(const Settings &) final { return true; }
	int32_t Decode(const webrtc::EncodedImage &, int64_t) final { return 0; }
	int32_t Decode(const webrtc::EncodedImage &, bool, int64_t) final { return 0; }
	int32_t RegisterDecodeCompleteCallback(webrtc::DecodedImageCallback *) final { return 0; }
	int32_t Release() final { return 0; }
	DecoderInfo GetDecoderInfo() const final { return {ImplementationName(), false}; }
	const char *ImplementationName() const final { return "unknown"; }
};

class VideoDecoders final : public webrtc::VideoDecoderFactory
{
	public:
	explicit VideoDecoders(std::unique_ptr<webrtc::VideoDecoderFactory> &&real)
		: m_real(WTFMove(real)) {
	}

	private:
	std::vector<webrtc::SdpVideoFormat> GetSupportedFormats() const final { return m_real->GetSupportedFormats(); }
	CodecSupport QueryCodecSupport(const webrtc::SdpVideoFormat &format, bool scaling) const final { return m_real->QueryCodecSupport(format, scaling); }
	std::unique_ptr<webrtc::VideoDecoder> CreateVideoDecoder(const webrtc::SdpVideoFormat &) final { return makeUniqueWithoutFastMallocCheck<VideoDecoder>(); }

	std::unique_ptr<webrtc::VideoDecoderFactory> m_real;
};

}  // namespace WebCore::TsumugiSilentFormats
