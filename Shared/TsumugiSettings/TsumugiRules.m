#import "TsumugiRules.h"

TsumugiPermissions TsumugiStricter(TsumugiPermissions first, TsumugiPermissions second) {
	return MIN(first & TSUMUGI_PERMISSION_COMPILER, second & TSUMUGI_PERMISSION_COMPILER) | (first & second & ~TSUMUGI_PERMISSION_COMPILER);
}

TsumugiPermissions TsumugiLooser(TsumugiPermissions first, TsumugiPermissions second) {
	return MAX(first & TSUMUGI_PERMISSION_COMPILER, second & TSUMUGI_PERMISSION_COMPILER) | ((first | second) & ~TSUMUGI_PERMISSION_COMPILER);
}

TsumugiPermissions TsumugiGeneralPermissions(NSDictionary<NSString *, id> *settings) {
	TsumugiPermissions permissions = 0;
	NSString *compiler = TsumugiSettingText(settings, TSUMUGI_SETTING_COMPILER);
	if ([compiler isEqualToString:TSUMUGI_COMPILER_BASIC]) permissions = 1;
	if ([compiler isEqualToString:TSUMUGI_COMPILER_FULL]) permissions = TsumugiSettingIsOn(settings, TSUMUGI_SETTING_WEBASSEMBLY) ? 3 : 2;

	if (TsumugiSettingIsOn(settings, TSUMUGI_SETTING_WEBGL)) permissions |= TSUMUGI_PERMISSION_WEBGL;
	if (TsumugiSettingIsOn(settings, TSUMUGI_SETTING_VOICE_CALLS)) permissions |= TSUMUGI_PERMISSION_VOICE;
	if (TsumugiSettingIsOn(settings, TSUMUGI_SETTING_VIDEO_CALLS)) permissions |= TSUMUGI_PERMISSION_VIDEO;

	return permissions;
}

static TsumugiPermissions TsumugiPermissionsWithRule(NSDictionary<NSString *, id> *settings, NSDictionary<NSString *, id> *rule) {
	NSMutableDictionary<NSString *, id> *merged = [settings mutableCopy];
	[merged addEntriesFromDictionary:rule];
	return TsumugiGeneralPermissions(merged);
}

static NSString *TsumugiCleanName(NSString *website) {
	NSString *name = website.lowercaseString;
	return [name hasSuffix:@"."] ? [name substringToIndex:name.length - 1] : name;
}

static NSString *TsumugiNameAbove(NSString *name) {
	NSUInteger dot = [name rangeOfString:@"."].location;
	return dot == NSNotFound ? nil : [name substringFromIndex:dot + 1];
}

NSDictionary<NSString *, id> *TsumugiRuleFor(NSDictionary<NSString *, id> *settings, NSString *website, NSMutableArray<NSDictionary *> *limits) {
	NSDictionary<NSString *, NSDictionary *> *rules = settings[TSUMUGI_SETTING_RULES];
	NSString *own = rules.count ? TsumugiCleanName(website) : nil;

	for (NSString *name = own; name.length; name = TsumugiNameAbove(name)) {
		NSDictionary<NSString *, id> *rule = rules[name];
		if (!rule) continue;

		BOOL included = [name isEqualToString:own] || [[@"www." stringByAppendingString:name] isEqualToString:own] || TsumugiSettingIsOn(rule, TSUMUGI_SETTING_SUBDOMAINS);
		if (included) return rule;

		[limits addObject:rule];
	}

	return nil;
}

TsumugiPermissions TsumugiPermissionsFor(NSDictionary<NSString *, id> *settings, NSString *website, BOOL secure) {
	NSMutableArray<NSDictionary *> *limits = [NSMutableArray array];
	NSDictionary<NSString *, id> *rule = TsumugiRuleFor(settings, website, limits);

	TsumugiPermissions general = TsumugiGeneralPermissions(settings);
	TsumugiPermissions permissions = rule ? TsumugiPermissionsWithRule(settings, rule) : general;
	if (!secure) permissions = TsumugiStricter(permissions, general);

	for (NSDictionary<NSString *, id> *limit in limits)
		permissions = TsumugiStricter(permissions, TsumugiPermissionsWithRule(settings, limit));

	return permissions;
}

// Of the website and of every name below it that has no rule of its own.
static TsumugiPermissions TsumugiPermissionsAround(NSDictionary<NSString *, id> *settings, NSString *website, BOOL secure) {
	NSString *below = [@"*." stringByAppendingString:website];
	return TsumugiStricter(TsumugiPermissionsFor(settings, website, secure), TsumugiPermissionsFor(settings, below, secure));
}

TsumugiPermissions TsumugiStrictestPermissionsBelow(NSDictionary<NSString *, id> *settings, NSString *domain, BOOL secure) {
	NSString *name = TsumugiCleanName(domain) ?: @"";
	NSString *ending = [@"." stringByAppendingString:name];
	TsumugiPermissions strictest = TsumugiPermissionsAround(settings, name, secure);

	NSDictionary<NSString *, NSDictionary *> *rules = settings[TSUMUGI_SETTING_RULES];
	for (NSString *website in rules)
		if ([website hasSuffix:ending]) strictest = TsumugiStricter(strictest, TsumugiPermissionsAround(settings, website, secure));

	return strictest;
}

TsumugiPermissions TsumugiStrictestPermissions(NSDictionary<NSString *, id> *settings) {
	TsumugiPermissions strictest = TsumugiGeneralPermissions(settings);

	NSDictionary<NSString *, NSDictionary *> *rules = settings[TSUMUGI_SETTING_RULES];
	for (NSString *website in rules)
		strictest = TsumugiStricter(strictest, TsumugiPermissionsWithRule(settings, rules[website]));

	return strictest;
}

TsumugiPermissions TsumugiLoosestPermissions(NSDictionary<NSString *, id> *settings) {
	TsumugiPermissions loosest = TsumugiGeneralPermissions(settings);

	NSDictionary<NSString *, NSDictionary *> *rules = settings[TSUMUGI_SETTING_RULES];
	for (NSString *website in rules)
		loosest = TsumugiLooser(loosest, TsumugiPermissionsWithRule(settings, rules[website]));

	return loosest;
}
