#pragma once

#import <Foundation/Foundation.h>
#import <unicode/uidna.h>

#import "../../Shared/TsumugiSettings/TsumugiSettings.h"

// The website in what the user typed or pasted, which can be a whole address. nil if there is none that a rule can be for.
NSString *TsumugiWebsiteFromText(NSString *text);
