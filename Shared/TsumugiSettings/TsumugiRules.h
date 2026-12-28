#pragma once

#import "TsumugiSettings.h"

// What the scripts of a page may do. A page process gets this when it starts and keeps it until it ends.
typedef uint32_t TsumugiPermissions;

// 0: no JIT, 1: the basic one, 2: the full one, 3: the full one and WebAssembly.
#define TSUMUGI_PERMISSION_COMPILER 3u
#define TSUMUGI_PERMISSION_WEBGL 4u
#define TSUMUGI_PERMISSION_VOICE 8u
#define TSUMUGI_PERMISSION_VIDEO 16u

// Every part of the result is the stricter or the looser one of the two.
TsumugiPermissions TsumugiStricter(TsumugiPermissions first, TsumugiPermissions second);
TsumugiPermissions TsumugiLooser(TsumugiPermissions first, TsumugiPermissions second);

// The rule that counts for this website: its own or the closest one above that includes it. "limits" gets the rules on the way that don't include it, because they can still take permissions away.
NSDictionary<NSString *, id> *TsumugiRuleFor(NSDictionary<NSString *, id> *settings, NSString *website, NSMutableArray<NSDictionary *> *limits);

TsumugiPermissions TsumugiGeneralPermissions(NSDictionary<NSString *, id> *settings);

// Without https, somebody on the same network can pose as the website. A rule only takes permissions away then.
TsumugiPermissions TsumugiPermissionsFor(NSDictionary<NSString *, id> *settings, NSString *website, BOOL secure);

// The strictest permissions of any page on this domain, for scripts that work for all of them.
TsumugiPermissions TsumugiStrictestPermissionsBelow(NSDictionary<NSString *, id> *settings, NSString *domain, BOOL secure);

// The strictest permissions of any page at all.
TsumugiPermissions TsumugiStrictestPermissions(NSDictionary<NSString *, id> *settings);

// No page process gets more than this, whatever the app that starts it asks for.
TsumugiPermissions TsumugiLoosestPermissions(NSDictionary<NSString *, id> *settings);
