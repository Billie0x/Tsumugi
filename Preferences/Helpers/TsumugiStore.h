#pragma once

#import <Foundation/Foundation.h>
#import <fcntl.h>
#import <spawn.h>
#import <sys/wait.h>
#import <unistd.h>

#import "../../Shared/TsumugiSettings/TsumugiFolder.h"

NSDictionary<NSString *, id> *TsumugiStoredSettings(void);

// The settings live in a file that only root can change, so saving goes through tsumugi-settings.
TsumugiAnswer TsumugiStoreSettings(NSDictionary<NSString *, id> *settings);

// The websites that have a rule, in alphabetical order.
NSArray<NSString *> *TsumugiStoredWebsites(void);

// Adds an empty rule or keeps the one that is there.
TsumugiAnswer TsumugiAddRule(NSString *website);

TsumugiAnswer TsumugiRemoveRule(NSString *website);
