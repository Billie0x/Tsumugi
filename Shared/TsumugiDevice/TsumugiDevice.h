#pragma once

#import <MobileGestalt/MobileGestalt.h>
#import <UIKit/UIKit.h>

#import "../TsumugiSettings/TsumugiSettings.h"
#import "../TsumugiSettings/TsumugiVersions.h"

// WebKit asks for websites made for a Mac on every iPad except the mini.
BOOL TsumugiPosesAsMac(void);

// What Safari tells websites on this device while nothing is changed, for each of TsumugiIdentityKeys.
NSDictionary<NSString *, NSString *> *TsumugiStandardIdentity(void);
