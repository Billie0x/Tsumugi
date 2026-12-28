#pragma once

#import <Foundation/Foundation.h>
#import <objc/runtime.h>

// Returns the function to use for one of the data detector functions whose answers changed with iOS 17, or NULL for any other.
void *TsumugiDetectionFunction(const char *name, void *symbol);
