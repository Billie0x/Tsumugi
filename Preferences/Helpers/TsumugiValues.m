#import "TsumugiValues.h"

// The main page with the changes of the rule on top.
static NSDictionary<NSString *, id> *TsumugiShown(NSDictionary<NSString *, id> *settings, NSString *website) {
	NSDictionary<NSString *, id> *rule = website ? settings[TSUMUGI_SETTING_RULES][website] : nil;
	if (!rule) return settings;

	NSMutableDictionary<NSString *, id> *shown = [settings mutableCopy];
	[shown addEntriesFromDictionary:rule];
	return shown;
}

// A value of nil removes the setting.
static NSDictionary<NSString *, id> *TsumugiWithValue(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key, id value) {
	NSMutableDictionary<NSString *, id> *changed = [settings mutableCopy];
	if (!website) {
		changed[key] = value;
		return changed;
	}

	NSMutableDictionary<NSString *, NSDictionary *> *rules = [settings[TSUMUGI_SETTING_RULES] mutableCopy] ?: [NSMutableDictionary dictionary];
	NSMutableDictionary<NSString *, id> *rule = [rules[website] mutableCopy] ?: [NSMutableDictionary dictionary];

	rule[key] = value;
	rules[website] = rule;
	changed[TSUMUGI_SETTING_RULES] = rules;

	return changed;
}

BOOL TsumugiShownSwitch(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key) {
	if ([key isEqualToString:TSUMUGI_SETTING_WEBASSEMBLY] && ![TsumugiShownCompiler(settings, website) isEqualToString:TSUMUGI_COMPILER_FULL]) return NO;

	return TsumugiSettingIsOn(TsumugiShown(settings, website), key);
}

NSString *TsumugiShownCompiler(NSDictionary<NSString *, id> *settings, NSString *website) {
	return TsumugiSettingText(TsumugiShown(settings, website), TSUMUGI_SETTING_COMPILER) ?: TSUMUGI_COMPILER_OFF;
}

NSString *TsumugiShownIdentity(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key, NSDictionary<NSString *, NSString *> *standard) {
	return TsumugiIdentityFor(settings, website, key) ?: standard[key];
}

NSDictionary<NSString *, id> *TsumugiWithSwitch(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key, BOOL on) {
	NSDictionary<NSString *, id> *without = TsumugiWithValue(settings, website, key, nil);
	return TsumugiShownSwitch(without, website, key) == on ? without : TsumugiWithValue(settings, website, key, @(on));
}

NSDictionary<NSString *, id> *TsumugiWithCompiler(NSDictionary<NSString *, id> *settings, NSString *website, NSString *compiler) {
	NSDictionary<NSString *, id> *changed = TsumugiWithValue(settings, website, TSUMUGI_SETTING_COMPILER, nil);
	if (![TsumugiShownCompiler(changed, website) isEqualToString:compiler]) changed = TsumugiWithValue(settings, website, TSUMUGI_SETTING_COMPILER, compiler);

	return [compiler isEqualToString:TSUMUGI_COMPILER_FULL] ? changed : TsumugiWithValue(changed, website, TSUMUGI_SETTING_WEBASSEMBLY, nil);
}

// Drops the texts that would be shown anyway, because another change can make them fit.
static NSDictionary<NSString *, id> *TsumugiWithoutFittingTexts(NSDictionary<NSString *, id> *settings, NSString *website, NSDictionary<NSString *, NSString *> *standard) {
	NSDictionary<NSString *, id> *changed = settings;
	for (NSString *key in @[TSUMUGI_SETTING_PLATFORM, TSUMUGI_SETTING_VENDOR]) {
		NSDictionary<NSString *, id> *without = TsumugiWithValue(changed, website, key, nil);
		if ([TsumugiShownIdentity(without, website, key, standard) isEqualToString:TsumugiShownIdentity(changed, website, key, standard)]) changed = without;
	}

	return changed;
}

static NSDictionary<NSString *, id> *TsumugiWithoutUserAgentParts(NSDictionary<NSString *, id> *settings, NSString *website) {
	NSDictionary<NSString *, id> *changed = settings;
	for (NSString *key in TsumugiUserAgentKeys())
		changed = TsumugiWithValue(changed, website, key, nil);

	return changed;
}

NSDictionary<NSString *, id> *TsumugiWithUserAgentParts(NSDictionary<NSString *, id> *settings, NSString *website, NSDictionary<NSString *, NSString *> *parts, NSDictionary<NSString *, NSString *> *standard) {
	NSDictionary<NSString *, id> *changed = TsumugiWithoutUserAgentParts(settings, website);
	BOOL shownAnyway = YES;
	for (NSString *key in TsumugiUserAgentKeys())
		if (![parts[key] isEqualToString:TsumugiShownIdentity(changed, website, key, standard)]) shownAnyway = NO;

	if (!shownAnyway) {
		// A newer version of Tsumugi can change this device's own texts, so they aren't stored as they are now.
		for (NSString *key in TsumugiUserAgentKeys()) {
			BOOL own = [parts[key] isEqualToString:standard[key]];
			changed = TsumugiWithValue(changed, website, key, !own ? parts[key] : website ? @""
																						  : nil);
		}
	}

	return TsumugiWithoutFittingTexts(changed, website, standard);
}

NSDictionary<NSString *, id> *TsumugiWithIdentity(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key, NSString *text, NSDictionary<NSString *, NSString *> *standard) {
	if (![TsumugiUserAgentKeys() containsObject:key]) return TsumugiWithoutFittingTexts(TsumugiWithValue(settings, website, key, text.length ? text : nil), website, standard);

	NSDictionary<NSString *, id> *before = TsumugiWithoutUserAgentParts(settings, website);
	NSMutableDictionary<NSString *, NSString *> *parts = [NSMutableDictionary dictionary];
	for (NSString *part in TsumugiUserAgentKeys())
		parts[part] = TsumugiShownIdentity(settings, website, part, standard);
	parts[key] = text.length ? text : TsumugiShownIdentity(before, website, key, standard);

	return TsumugiWithUserAgentParts(settings, website, parts, standard);
}
