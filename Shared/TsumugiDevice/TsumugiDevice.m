#import "TsumugiDevice.h"

enum { TsumugiOtherScreen = 4 };
enum { TsumugiMiniScreen = 6 };
enum { TsumugiNewerMiniScreen = 7 };

static BOOL TsumugiRunsAsPadApp(void) {
	return UIDevice.currentDevice.userInterfaceIdiom == UIUserInterfaceIdiomPad;
}

BOOL TsumugiPosesAsMac(void) {
	if (!TsumugiRunsAsPadApp()) return NO;

	int screen = MGGetSInt32Answer(CFSTR("main-screen-class"), TsumugiOtherScreen);
	return screen != TsumugiMiniScreen && screen != TsumugiNewerMiniScreen;
}

NSDictionary<NSString *, NSString *> *TsumugiStandardIdentity(void) {
	// Apps made only for the iPhone say that they run on one.
	BOOL pad = TsumugiRunsAsPadApp();
	NSString *model = UIDevice.currentDevice.model;
	if (!pad && [model isEqualToString:@"iPad"]) model = @"iPhone";

	NSString *version = [TSUMUGI_REPORTED_SYSTEM stringByReplacingOccurrencesOfString:@"." withString:@"_"];
	NSString *device = [NSString stringWithFormat:@"%@; CPU %@ %@ like Mac OS X", model, pad ? @"OS" : @"iPhone OS", version];
	BOOL mac = TsumugiPosesAsMac();

	return @{
		TSUMUGI_SETTING_DEVICE: mac ? @"Macintosh; Intel Mac OS X 10_15_7" : device,
		TSUMUGI_SETTING_ENGINE: @"AppleWebKit/605.1.15 (KHTML, like Gecko)",
		TSUMUGI_SETTING_BROWSER: mac ? @"Version/" TSUMUGI_REPORTED_SAFARI " Safari/605.1.15" : @"Version/" TSUMUGI_REPORTED_SAFARI " Mobile/15E148 Safari/604.1",
		TSUMUGI_SETTING_PLATFORM: mac ? @"MacIntel" : model,
		TSUMUGI_SETTING_VENDOR: @"Apple Computer, Inc.",
	};
}
