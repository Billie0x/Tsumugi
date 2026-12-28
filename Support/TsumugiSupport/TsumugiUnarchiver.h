#pragma once

#import <Foundation/Foundation.h>
#import <objc/runtime.h>

@interface NSKeyedUnarchiver (TsumugiStrictDecoding)
- (void)_enableStrictSecureDecodingMode;
@end

// Reads the objects WebKit's processes send each other. iOS 17's WebKit reads all of them strictly, and ends the page's process when one doesn't pass.
__attribute__((visibility("default")))
@interface TsumugiUnarchiver : NSKeyedUnarchiver
@end
