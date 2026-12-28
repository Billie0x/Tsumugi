#pragma once

#import <CoreFoundation/CoreFoundation.h>
#import <Foundation/Foundation.h>
#import <WebKit/WebKit.h>
#import <objc/runtime.h>

#import "../../Shared/TsumugiDevice/TsumugiDevice.h"
#import "TsumugiLibraries.h"

#define TSUMUGI_EXPORT __attribute__((visibility("default")))

extern CFDictionaryRef _CFCopySystemVersionDictionary(void);
extern const CFStringRef _kCFSystemVersionProductVersionKey;

@interface WKWebView (Tsumugi)
- (NSString *)_applicationNameForUserAgent;
@end

// WebKit only asks for this to name the iOS version in the user agent.
TSUMUGI_EXPORT CFDictionaryRef TsumugiCopySystemVersion(void);

void TsumugiPrepareUserAgent(void);

// What this app tells a website by itself, for each of TsumugiUserAgentKeys. Only Safari has "Version" and "Safari" in the browser part. Other apps have a name of their own there or none.
NSDictionary<NSString *, NSString *> *TsumugiOwnUserAgentParts(NSString *website);
