#import "TsumugiUserAgent.h"

// What WebKit puts there for an app without a name. Pages for a Mac don't get it.
static NSString *const TsumugiNoAppName = @"Mobile/15E148";

static NSHashTable<WKWebView *> *TsumugiWebViews;

CFDictionaryRef TsumugiCopySystemVersion(void) {
	CFDictionaryRef system = _CFCopySystemVersionDictionary();
	if (!system) return NULL;

	NSMutableDictionary *changed = [(__bridge_transfer NSDictionary *)system mutableCopy];
	changed[(__bridge NSString *)_kCFSystemVersionProductVersionKey] = TSUMUGI_REPORTED_SYSTEM;
	return CFBridgingRetain(changed);
}

// Safari and some apps add "Version/16.3" themselves.
static NSString *TsumugiChangedName(NSString *name) {
	return [name stringByReplacingOccurrencesOfString:@"Version/[0-9.]+" withString:@"Version/" TSUMUGI_REPORTED_SAFARI options:NSRegularExpressionSearch range:NSMakeRange(0, name.length)];
}

static void TsumugiChangeName(Class class, NSString *selectorName) {
	SEL selector = NSSelectorFromString(selectorName);
	Method method = class_getInstanceMethod(class, selector);
	if (!method) return;

	NSString *(*original)(id, SEL) = (NSString * (*)(id, SEL)) method_getImplementation(method);
	method_setImplementation(method, imp_implementationWithBlock(^NSString *(id object) {
		return TsumugiChangedName(original(object, selector));
	}));
}

static void TsumugiChangeNameSetter(Class class, NSString *selectorName) {
	SEL selector = NSSelectorFromString(selectorName);
	Method method = class_getInstanceMethod(class, selector);
	if (!method) return;

	void (*original)(id, SEL, NSString *) = (void (*)(id, SEL, NSString *))method_getImplementation(method);
	method_setImplementation(method, imp_implementationWithBlock(^(id object, NSString *name) {
		original(object, selector, TsumugiChangedName(name));
	}));
}

static void TsumugiRememberWebViews(Class class) {
	SEL selector = NSSelectorFromString(@"_initializeWithConfiguration:");
	Method method = class_getInstanceMethod(class, selector);
	if (!method) return;

	TsumugiWebViews = [NSHashTable weakObjectsHashTable];
	void (*original)(id, SEL, id) = (void (*)(id, SEL, id))method_getImplementation(method);
	method_setImplementation(method, imp_implementationWithBlock(^(WKWebView *view, WKWebViewConfiguration *configuration) {
		original(view, selector, configuration);
		[TsumugiWebViews addObject:view];
	}));
}

// WebKit doesn't say which view asks. It only matters in apps that give their views different names.
static WKWebView *TsumugiWebViewFor(NSString *website) {
	WKWebView *best;
	NSInteger bestMatch = -1;
	for (WKWebView *view in TsumugiWebViews) {
		NSInteger match = ([view.URL.host isEqualToString:website] ? 2 : 0) + (view.window ? 1 : 0);
		if (view.customUserAgent.length || match <= bestMatch) continue;

		best = view;
		bestMatch = match;
	}

	return best;
}

NSDictionary<NSString *, NSString *> *TsumugiOwnUserAgentParts(NSString *website) {
	NSMutableDictionary<NSString *, NSString *> *parts = [[TsumugiStandardIdentity() dictionaryWithValuesForKeys:TsumugiUserAgentKeys()] mutableCopy];
	NSArray<NSString *> *safari = @[@"com.apple.mobilesafari", @"com.apple.SafariViewService"];
	if ([safari containsObject:NSBundle.mainBundle.bundleIdentifier ?: @""]) return parts;

	NSString *name = [TsumugiWebViewFor(website) _applicationNameForUserAgent] ?: TsumugiNoAppName;
	parts[TSUMUGI_SETTING_BROWSER] = TsumugiPosesAsMac() && [name isEqualToString:TsumugiNoAppName] ? nil : name;
	return parts;
}

void TsumugiPrepareUserAgent(void) {
	static BOOL done;
	Class view = done ? Nil : TsumugiOwnClass("WKWebView");
	Class configuration = done ? Nil : TsumugiOwnClass("WKWebViewConfiguration");
	if (!view || !configuration) return;

	done = YES;
	TsumugiRememberWebViews(view);
	TsumugiChangeName(configuration, @"applicationNameForUserAgent");
	TsumugiChangeName(configuration, @"_applicationNameForDesktopUserAgent");
	TsumugiChangeNameSetter(configuration, @"setApplicationNameForUserAgent:");
	TsumugiChangeNameSetter(configuration, @"_setApplicationNameForDesktopUserAgent:");
	TsumugiChangeNameSetter(view, @"_setApplicationNameForUserAgent:");

	// Safari on an iPad gives each page its text here.
	Class page = TsumugiOwnClass("WKWebpagePreferences");
	TsumugiChangeNameSetter(page, @"_setApplicationNameForUserAgentWithModernCompatibility:");
	if ([NSBundle.mainBundle.bundleIdentifier isEqualToString:@"com.apple.mobilesafari"]) TsumugiChangeNameSetter(page, @"_setCustomUserAgent:");
}
