#import "TsumugiWebsite.h"

// Browsers send names with other letters to servers in a spelling that starts with xn--, and rules use the same one.
static NSString *TsumugiSentName(NSString *name) {
	UErrorCode status = U_ZERO_ERROR;
	UIDNA *converter = uidna_openUTS46(UIDNA_CHECK_BIDI | UIDNA_CHECK_CONTEXTJ | UIDNA_NONTRANSITIONAL_TO_UNICODE | UIDNA_NONTRANSITIONAL_TO_ASCII, &status);
	if (U_FAILURE(status)) return nil;

	char sent[256] = {0};
	UIDNAInfo info = UIDNA_INFO_INITIALIZER;
	uidna_nameToASCII_UTF8(converter, name.UTF8String, -1, sent, sizeof sent - 1, &info, &status);
	uidna_close(converter);

	return U_FAILURE(status) || info.errors ? nil : @(sent);
}

NSString *TsumugiWebsiteFromText(NSString *text) {
	NSString *name = [text stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];

	NSRange scheme = [name rangeOfString:@"://"];
	if (scheme.location != NSNotFound) name = [name substringFromIndex:NSMaxRange(scheme)];

	name = [name componentsSeparatedByCharactersInSet:[NSCharacterSet characterSetWithCharactersInString:@"/?#"]].firstObject;
	name = [name componentsSeparatedByString:@"@"].lastObject;
	name = [name componentsSeparatedByString:@":"].firstObject;
	while ([name hasSuffix:@"."]) name = [name substringToIndex:name.length - 1];

	name = name.length ? TsumugiSentName(name).lowercaseString : nil;
	NSString *withoutWWW = [name hasPrefix:@"www."] ? [name substringFromIndex:4] : name;
	if (TsumugiIsWebsite(withoutWWW)) return withoutWWW;

	return TsumugiIsWebsite(name) ? name : nil;
}
