#pragma once

#import "TsumugiRules.h"

// The parts of a complete user agent for each of TsumugiUserAgentKeys. nil if putting them together again would give another text.
NSDictionary<NSString *, NSString *> *TsumugiUserAgentParts(NSString *userAgent);
NSString *TsumugiUserAgentWithParts(NSDictionary<NSString *, NSString *> *parts);

// YES if this user agent has all of these parts. Without a part, it's NO.
BOOL TsumugiHasUserAgentParts(NSString *userAgent, NSDictionary<NSString *, NSString *> *parts);

// Only the parts that the user changed for this website. A rule with a part of its own leaves out every text of the main page, so two browsers don't get mixed.
NSDictionary<NSString *, NSString *> *TsumugiChosenUserAgentParts(NSDictionary<NSString *, id> *settings, NSString *website);

// YES if the user changed parts for all websites or for one of them and this user agent has them.
BOOL TsumugiIsChosenUserAgent(NSDictionary<NSString *, id> *settings, NSString *userAgent);

// What a website is told for one of TsumugiIdentityKeys. nil stands for what this device says by itself.
// Until the user changes them, the platform fits the device and the vendor fits the browser.
NSString *TsumugiIdentityFor(NSDictionary<NSString *, id> *settings, NSString *website, NSString *key);

// What scripts get as navigator.appVersion with this user agent. nil if that is the text after "Mozilla/", which WebKit answers by itself.
NSString *TsumugiAppVersionFor(NSString *userAgent);
