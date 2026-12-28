#import "main.h"

static NSString *const TsumugiServer = @"http://127.0.0.1:8801";

// A browser that a script on the Mac steers. It asks for one command at a time and sends the answer back.
@interface TsumugiSteeredBrowser : UIResponder <UIApplicationDelegate, WKNavigationDelegate, WKUIDelegate>
@property (nonatomic, strong) UIWindow *window;
@property (nonatomic, strong) UIViewController *controller;
@property (nonatomic, strong) NSMutableDictionary<NSString *, WKWebView *> *views;
@property (nonatomic, strong) NSMutableArray<NSString *> *endings;
@end

@implementation TsumugiSteeredBrowser

- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
	self.views = [NSMutableDictionary dictionary];
	self.endings = [NSMutableArray array];
	self.controller = [UIViewController new];
	self.controller.view.backgroundColor = UIColor.systemBackgroundColor;

	self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
	self.window.rootViewController = self.controller;
	[self.window makeKeyAndVisible];

	application.idleTimerDisabled = YES;
	[self askForCommand];
	return YES;
}

- (void)send:(NSString *)path body:(id)body then:(void (^)(NSDictionary *answer))then {
	NSMutableURLRequest *request = [NSMutableURLRequest requestWithURL:[NSURL URLWithString:[TsumugiServer stringByAppendingString:path]]];
	request.timeoutInterval = 600;
	if (body) {
		request.HTTPMethod = @"POST";
		request.HTTPBody = [NSJSONSerialization dataWithJSONObject:body options:NSJSONWritingFragmentsAllowed error:nil];
	}

	[[NSURLSession.sharedSession dataTaskWithRequest:request completionHandler:^(NSData *data, NSURLResponse *response, NSError *error) {
		NSDictionary *answer = data.length ? [NSJSONSerialization JSONObjectWithData:data options:0 error:nil] : nil;
		dispatch_async(dispatch_get_main_queue(), ^{ then(answer); });
	}] resume];
}

- (void)askForCommand {
	[self send:@"/command" body:nil then:^(NSDictionary *command) {
		if (!command) {
			dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC), dispatch_get_main_queue(), ^{ [self askForCommand]; });
			return;
		}

		[self run:command then:^(id answer) {
			[self send:@"/answer" body:answer ?: NSNull.null then:^(NSDictionary *ignored) { [self askForCommand]; }];
		}];
	}];
}

- (WKWebView *)addView:(NSString *)name configuration:(WKWebViewConfiguration *)configuration {
	WKWebView *view = [[WKWebView alloc] initWithFrame:self.controller.view.bounds configuration:configuration];
	view.navigationDelegate = self;
	view.UIDelegate = self;
	view.allowsBackForwardNavigationGestures = YES;
	[self.controller.view addSubview:view];
	self.views[name] = view;
	return view;
}

- (void)run:(NSDictionary *)command then:(void (^)(id answer))then {
	NSString *action = command[@"do"], *name = command[@"view"] ?: @"main";
	WKWebView *view = self.views[name];

	if ([action isEqualToString:@"views"]) {
		NSMutableDictionary *answer = [NSMutableDictionary dictionary];
		[self.views enumerateKeysAndObjectsUsingBlock:^(NSString *key, WKWebView *shown, BOOL *stop) {
			answer[key] = @{@"process": @([shown _webProcessIdentifier]),
				@"address": shown.URL.absoluteString ?: @"",
				@"loading": @(shown.loading),
				@"title": shown.title ?: @""};
		}];
		return then(@{@"views": answer, @"endings": self.endings});
	}

	if ([action isEqualToString:@"new"]) {
		WKWebViewConfiguration *configuration = [WKWebViewConfiguration new];
		configuration.preferences.javaScriptCanOpenWindowsAutomatically = YES;

		// Two pages in this app call each other without a tap or a server that tells them their addresses.
		configuration.mediaTypesRequiringUserActionForPlayback = WKAudiovisualMediaTypeNone;
		[configuration.preferences _setICECandidateFilteringEnabled:NO];

		if (command[@"name"]) configuration.applicationNameForUserAgent = command[@"name"];
		if (command[@"private"]) configuration.websiteDataStore = WKWebsiteDataStore.nonPersistentDataStore;
		if (command[@"single"]) {
			_WKProcessPoolConfiguration *pool = [NSClassFromString(@"_WKProcessPoolConfiguration") new];
			pool.usesSingleWebProcess = YES;
			configuration.processPool = [[WKProcessPool alloc] _initWithConfiguration:pool];
		}
		[self addView:name configuration:configuration];
		if (command[@"agent"]) self.views[name].customUserAgent = command[@"agent"];
	}

	if ([action isEqualToString:@"load"]) {
		NSMutableURLRequest *request = [NSMutableURLRequest requestWithURL:[NSURL URLWithString:command[@"address"]]];
		if (command[@"body"]) {
			request.HTTPMethod = @"POST";
			request.HTTPBody = [command[@"body"] dataUsingEncoding:NSUTF8StringEncoding];
		}
		[view loadRequest:request];
	}

	if ([action isEqualToString:@"html"]) [view loadHTMLString:command[@"text"] baseURL:command[@"address"] ? [NSURL URLWithString:command[@"address"]] : nil];
	if ([action isEqualToString:@"back"]) [view goBack];
	if ([action isEqualToString:@"forward"]) [view goForward];
	if ([action isEqualToString:@"reload"]) [view reload];
	if ([action isEqualToString:@"restore"]) {
		if (@available(iOS 15, *)) view.interactionState = self.views[command[@"from"]].interactionState;
	}
	if ([action isEqualToString:@"hide"]) [view removeFromSuperview];
	if ([action isEqualToString:@"show"]) [self.controller.view addSubview:view];

	if ([action isEqualToString:@"close"]) {
		[view removeFromSuperview];
		[self.views removeObjectForKey:name];
	}

	if ([action isEqualToString:@"script"]) {
		if (!view) return then(@{@"error": @"no such view"});

		[view callAsyncJavaScript:command[@"code"] arguments:nil inFrame:nil inContentWorld:WKContentWorld.pageWorld completionHandler:^(id value, NSError *error) {
			then(error ? @{@"error": error.userInfo[@"WKJavaScriptExceptionMessage"] ?: error.localizedDescription} : @{@"value": value ?: NSNull.null});
		}];
		return;
	}

	then(@{@"done": action});
}

- (WKWebView *)webView:(WKWebView *)webView createWebViewWithConfiguration:(WKWebViewConfiguration *)configuration forNavigationAction:(WKNavigationAction *)action windowFeatures:(WKWindowFeatures *)features {
	return [self addView:[NSString stringWithFormat:@"window %lu", (unsigned long)self.views.count] configuration:configuration];
}

// Asking is enough for the tests, so nothing is ever recorded.
- (void)webView:(WKWebView *)webView requestMediaCapturePermissionForOrigin:(WKSecurityOrigin *)origin initiatedByFrame:(WKFrameInfo *)frame type:(WKMediaCaptureType)type decisionHandler:(void (^)(WKPermissionDecision decision))decisionHandler API_AVAILABLE(ios(15.0)) {
	decisionHandler(WKPermissionDecisionDeny);
}

- (void)webView:(WKWebView *)webView didReceiveAuthenticationChallenge:(NSURLAuthenticationChallenge *)challenge completionHandler:(void (^)(NSURLSessionAuthChallengeDisposition, NSURLCredential *))completionHandler {
	SecTrustRef trust = challenge.protectionSpace.serverTrust;
	if (!trust) return completionHandler(NSURLSessionAuthChallengePerformDefaultHandling, nil);

	NSMutableArray *certificates = [NSMutableArray array];
	for (CFIndex i = 0; i < SecTrustGetCertificateCount(trust); i++) [certificates addObject:(__bridge id)SecTrustGetCertificateAtIndex(trust, i)];
	[webView.configuration.websiteDataStore _allowTLSCertificateChain:certificates forHost:challenge.protectionSpace.host];
	completionHandler(NSURLSessionAuthChallengeUseCredential, [NSURLCredential credentialForTrust:trust]);
}

- (void)webViewWebContentProcessDidTerminate:(WKWebView *)webView {
	[self.endings addObject:webView.URL.absoluteString ?: @""];
}

- (void)webView:(WKWebView *)webView didFailProvisionalNavigation:(WKNavigation *)navigation withError:(NSError *)error {
	[self.endings addObject:[NSString stringWithFormat:@"%@ failed: %@", error.userInfo[NSURLErrorFailingURLStringErrorKey], error.localizedDescription]];
}

@end

int main(int argc, char *argv[]) {
	@autoreleasepool {
		return UIApplicationMain(argc, argv, nil, NSStringFromClass(TsumugiSteeredBrowser.class));
	}
}
