#pragma once

#import <Foundation/Foundation.h>

#import "../../Shared/TsumugiSettings/TsumugiIdentity.h"

// What the page shows and what it stores. Without a website, all of these are about the main page, and with one about its rule.
// Only what is different from the value a setting has anyway is stored, so the rest follows the main page or a newer version of Tsumugi.

BOOL TsumugiShownSwitch(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key);
NSString *TsumugiShownCompiler(NSDictionary<NSString *, id> *settings, NSString *website);

// "standard" has the text that this device sends by itself for each of TsumugiIdentityKeys.
NSString *TsumugiShownIdentity(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key, NSDictionary<NSString *, NSString *> *standard);

// These return the settings after a change.
NSDictionary<NSString *, id> *TsumugiWithSwitch(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key, BOOL on);

// Without the full JIT, WebAssembly is off, and it stays off when the full JIT comes back.
NSDictionary<NSString *, id> *TsumugiWithCompiler(NSDictionary<NSString *, id> *settings, NSString *website, NSString *compiler);

// An empty text brings back the one the field had before the user changed it.
NSDictionary<NSString *, id> *TsumugiWithIdentity(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key, NSString *text, NSDictionary<NSString *, NSString *> *standard);

// "parts" has a text for each of TsumugiUserAgentKeys. A rule stores all of them or none, so they stay together when the main page changes.
NSDictionary<NSString *, id> *TsumugiWithUserAgentParts(NSDictionary<NSString *, id> *settings, NSString *website, NSDictionary<NSString *, NSString *> *parts, NSDictionary<NSString *, NSString *> *standard);
