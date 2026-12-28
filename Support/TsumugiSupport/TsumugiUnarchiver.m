#import "TsumugiUnarchiver.h"

// These classes only pass the strict check from iOS 17 on. WebKit's own code for older systems leaves out the same ones.
static BOOL TsumugiPassesStrictCheck(NSSet<Class> *classes) {
	if (@available(iOS 17, *)) return YES;

	for (NSString *name in @[@"DDScannerResult", @"NSParagraphStyle", @"PKContact", @"PKPaymentMethod", @"RVItem"]) {
		Class class = objc_getClass(name.UTF8String);
		if (class && [classes containsObject:class]) return NO;
	}

	return YES;
}

@implementation TsumugiUnarchiver {
	BOOL _strict;
}

// WebKit asks for this before it says which classes it expects.
- (void)_enableStrictSecureDecodingMode {
	_strict = YES;
}

- (id)decodeObjectOfClasses:(NSSet<Class> *)classes forKey:(NSString *)key {
	if (_strict && TsumugiPassesStrictCheck(classes)) [super _enableStrictSecureDecodingMode];
	_strict = NO;

	return [super decodeObjectOfClasses:classes forKey:key];
}

@end
