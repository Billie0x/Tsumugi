#import "TsumugiIdentity.h"

static NSString *const TsumugiUserAgentStart = @"Mozilla/5.0 (";

// The end of the text in brackets that starts at the beginning, with the bracket. Brackets inside it belong to it.
static NSUInteger TsumugiBracketsEnd(NSString *text) {
	NSUInteger open = 0;
	for (NSUInteger index = 0; index < text.length; index++) {
		unichar character = [text characterAtIndex:index];
		if (character == '(') open++;
		if (character == ')') open--;
		if (!open) return index + 1;
	}

	return NSNotFound;
}

NSDictionary<NSString *, NSString *> *TsumugiUserAgentParts(NSString *userAgent) {
	if (![userAgent hasPrefix:TsumugiUserAgentStart]) return nil;

	NSString *fromDevice = [userAgent substringFromIndex:TsumugiUserAgentStart.length - 1];
	NSUInteger deviceEnd = TsumugiBracketsEnd(fromDevice);
	if (deviceEnd == NSNotFound || deviceEnd == fromDevice.length) return nil;

	// The engine is one name with a version, and most browsers add "(KHTML, like Gecko)" to it.
	NSString *fromEngine = [fromDevice substringFromIndex:deviceEnd + 1];
	NSUInteger engineEnd = [fromEngine rangeOfString:@" "].location;
	if (engineEnd == NSNotFound) return nil;

	NSString *afterName = [fromEngine substringFromIndex:engineEnd + 1];
	if ([afterName hasPrefix:@"("]) {
		NSUInteger end = TsumugiBracketsEnd(afterName);
		if (end == NSNotFound || end == afterName.length) return nil;
		engineEnd += 1 + end;
	}

	NSDictionary<NSString *, NSString *> *parts = @{
		TSUMUGI_SETTING_DEVICE: [fromDevice substringWithRange:NSMakeRange(1, deviceEnd - 2)],
		TSUMUGI_SETTING_ENGINE: [fromEngine substringToIndex:engineEnd],
		TSUMUGI_SETTING_BROWSER: [fromEngine substringFromIndex:engineEnd + 1],
	};
	for (NSString *part in parts.allValues)
		if (!part.length) return nil;

	return [TsumugiUserAgentWithParts(parts) isEqualToString:userAgent] ? parts : nil;
}

NSString *TsumugiUserAgentWithParts(NSDictionary<NSString *, NSString *> *parts) {
	NSString *userAgent = [NSString stringWithFormat:@"%@%@) %@", TsumugiUserAgentStart, parts[TSUMUGI_SETTING_DEVICE], parts[TSUMUGI_SETTING_ENGINE]];
	NSString *browser = parts[TSUMUGI_SETTING_BROWSER];
	return browser.length ? [NSString stringWithFormat:@"%@ %@", userAgent, browser] : userAgent;
}

BOOL TsumugiHasUserAgentParts(NSString *userAgent, NSDictionary<NSString *, NSString *> *parts) {
	NSString *device = parts[TSUMUGI_SETTING_DEVICE];
	NSString *engine = parts[TSUMUGI_SETTING_ENGINE];
	NSString *browser = parts[TSUMUGI_SETTING_BROWSER];

	if (device && ![userAgent hasPrefix:[NSString stringWithFormat:@"%@%@) ", TsumugiUserAgentStart, device]]) return NO;
	if (engine && ![[userAgent stringByAppendingString:@" "] containsString:[NSString stringWithFormat:@") %@ ", engine]]) return NO;
	if (browser && ![userAgent hasSuffix:[@" " stringByAppendingString:browser]]) return NO;

	return parts.count > 0;
}

static NSDictionary<NSString *, NSString *> *TsumugiStoredParts(NSDictionary<NSString *, id> *values) {
	NSMutableDictionary<NSString *, NSString *> *parts = [NSMutableDictionary dictionary];
	for (NSString *key in TsumugiUserAgentKeys())
		if (TsumugiSettingText(values, key).length) parts[key] = values[key];

	return parts;
}

static BOOL TsumugiHasOwnUserAgent(NSDictionary<NSString *, id> *rule) {
	for (NSString *key in TsumugiUserAgentKeys())
		if (rule[key]) return YES;

	return NO;
}

NSDictionary<NSString *, NSString *> *TsumugiChosenUserAgentParts(NSDictionary<NSString *, id> *settings, NSString *website) {
	NSDictionary<NSString *, id> *rule = TsumugiRuleFor(settings, website, nil);
	return TsumugiStoredParts(TsumugiHasOwnUserAgent(rule) ? rule : settings);
}

BOOL TsumugiIsChosenUserAgent(NSDictionary<NSString *, id> *settings, NSString *userAgent) {
	if (TsumugiHasUserAgentParts(userAgent, TsumugiStoredParts(settings))) return YES;

	NSDictionary<NSString *, NSDictionary *> *rules = settings[TSUMUGI_SETTING_RULES];
	for (NSString *website in rules)
		if (TsumugiHasUserAgentParts(userAgent, TsumugiStoredParts(rules[website]))) return YES;

	return NO;
}

static NSString *TsumugiPlatformFor(NSString *device) {
	NSArray<NSArray<NSString *> *> *platforms = @[
		@[@"iPhone", @"iPhone"],
		@[@"iPad", @"iPad"],
		@[@"iPod", @"iPod"],
		@[@"Android", @"Linux armv81"],
		@[@"Windows", @"Win32"],
		@[@"Macintosh", @"MacIntel"],
		@[@"Linux", @"Linux x86_64"],
		@[@"CrOS", @"Linux x86_64"],
	];

	for (NSArray<NSString *> *platform in platforms)
		if ([device containsString:platform[0]]) return platform[1];

	return nil;
}

static NSString *TsumugiVendorFor(NSString *browser) {
	if ([browser containsString:@"Firefox/"]) return @"";

	return [browser containsString:@"Chrome/"] ? @"Google Inc." : nil;
}

NSString *TsumugiIdentityFor(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key) {
	NSDictionary<NSString *, NSString *> *parts = TsumugiChosenUserAgentParts(settings, website);
	if ([TsumugiUserAgentKeys() containsObject:key]) return parts[key];

	NSDictionary<NSString *, id> *rule = TsumugiRuleFor(settings, website, nil);
	NSString *text = TsumugiSettingText(rule, key);
	if (!text && !TsumugiHasOwnUserAgent(rule)) text = TsumugiSettingText(settings, key);
	if (text) return text.length ? text : nil;

	return [key isEqualToString:TSUMUGI_SETTING_PLATFORM] ? TsumugiPlatformFor(parts[TSUMUGI_SETTING_DEVICE]) : TsumugiVendorFor(parts[TSUMUGI_SETTING_BROWSER]);
}

NSString *TsumugiAppVersionFor(NSString *userAgent) {
	NSDictionary<NSString *, NSString *> *parts = TsumugiUserAgentParts(userAgent);
	if (![parts[TSUMUGI_SETTING_ENGINE] hasPrefix:@"Gecko/"]) return nil;

	// Firefox only names the system there.
	NSString *system = [parts[TSUMUGI_SETTING_DEVICE] componentsSeparatedByString:@";"].firstObject;
	return [NSString stringWithFormat:@"5.0 (%@)", [system hasPrefix:@"Windows"] ? @"Windows" : system];
}
