#pragma once

#import <UIKit/UIKit.h>
#import <WebKit/WebKit.h>

@interface WKWebView (TsumugiPermissionsTest)
- (pid_t)_webProcessIdentifier;
@end

@interface _WKProcessPoolConfiguration : NSObject
@property (nonatomic) BOOL usesSingleWebProcess;
@end

@interface WKProcessPool (TsumugiPermissionsTest)
- (instancetype)_initWithConfiguration:(_WKProcessPoolConfiguration *)configuration;
@end

@interface WKPreferences (TsumugiPermissionsTest)
- (void)_setICECandidateFilteringEnabled:(BOOL)enabled;
@end

@interface WKWebsiteDataStore (TsumugiPermissionsTest)
- (void)_allowTLSCertificateChain:(NSArray *)certificates forHost:(NSString *)host;
@end
