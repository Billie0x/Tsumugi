#pragma once

#import <Foundation/Foundation.h>
#import <notify.h>
#import <os/lock.h>
#import <stdlib.h>
#import <xpc/xpc.h>

#import "../../Shared/TsumugiSettings/TsumugiIdentity.h"
#import "TsumugiLibraries.h"
#import "TsumugiUserAgent.h"

#define TSUMUGI_EXPORT __attribute__((visibility("default")))

// What the user chose, read from the folder above this library.
NSDictionary<NSString *, id> *TsumugiCurrentSettings(void);

// WebKit's own code asks these. scripts/fixes has the functions that use them.
TSUMUGI_EXPORT TsumugiPermissions TsumugiPermissionsForWebsite(CFStringRef website, bool secure);
TSUMUGI_EXPORT TsumugiPermissions TsumugiPermissionsForDomain(CFStringRef domain, bool secure);
TSUMUGI_EXPORT TsumugiPermissions TsumugiStandardPermissions(void);
TSUMUGI_EXPORT TsumugiPermissions TsumugiPermissionsForEveryWebsite(void);

// NULL if the user changed no part of it.
TSUMUGI_EXPORT CFStringRef TsumugiCopyUserAgentForWebsite(CFStringRef website);

// Everything the website is told, in one text that is different after a change.
TSUMUGI_EXPORT CFStringRef TsumugiCopyIdentityForWebsite(CFStringRef website);

// Whether this user agent has the parts that the user picked.
TSUMUGI_EXPORT bool TsumugiKnowsUserAgent(CFStringRef userAgent);

// What scripts on a website with this user agent are told. NULL if WebKit's own answer stays: the user changed nothing, or the app sends another user agent than the user's.
TSUMUGI_EXPORT CFStringRef TsumugiCopyAppVersion(CFStringRef website, CFStringRef userAgent);
TSUMUGI_EXPORT CFStringRef TsumugiCopyPlatform(CFStringRef website, CFStringRef userAgent);
TSUMUGI_EXPORT CFStringRef TsumugiCopyVendor(CFStringRef website, CFStringRef userAgent);

// Calls the function on the main thread every time the user changed something. Only the first call counts.
TSUMUGI_EXPORT void TsumugiWatchSettings(void (*changed)(void));

// What this page process may do. Before TsumugiTakePermissions, and in every other process, that is nothing.
TsumugiPermissions TsumugiOwnPermissions(void);

// Whether this process may do one of the things that aren't the JIT. The settings are about pages, so other processes always may.
TSUMUGI_EXPORT bool TsumugiMay(TsumugiPermissions permission);

// Whether this page process may show the website: it must not be able to do more than the website may.
TSUMUGI_EXPORT bool TsumugiMayShowWebsite(CFStringRef website, bool secure);

BOOL TsumugiIsPageProcess(void);

// Reads them from the message that starts a page process. JavaScriptCore must not have been used before.
void TsumugiTakePermissions(xpc_object_t startMessage);
