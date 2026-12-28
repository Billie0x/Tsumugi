#import "TsumugiDataDetection.h"

typedef struct {
	int32_t text;
	int32_t character;
} TsumugiSystemPlace;

typedef struct {
	int16_t unused;
	int16_t text;
	int32_t character;
} TsumugiPlace;

typedef struct {
	TsumugiSystemPlace start;
	TsumugiSystemPlace end;
} TsumugiSystemRange;

typedef struct {
	TsumugiPlace start;
	TsumugiPlace end;
} TsumugiRange;

static TsumugiSystemRange (*TsumugiSystemRangeForLink)(void *result);
static void *(*TsumugiSystemTextIdentifier)(void *query, CFIndex text);

// WebKit skips an item that starts before the first text.
static TsumugiRange TsumugiRangeForLink(void *result) {
	TsumugiSystemRange range = TsumugiSystemRangeForLink(result);
	if (range.start.text < 0 || range.start.text > INT16_MAX || range.end.text < 0 || range.end.text > INT16_MAX) return (TsumugiRange){{.text = -1}, {.text = -1}};

	return (TsumugiRange){
		{.text = (int16_t)range.start.text, .character = range.start.character},
		{.text = (int16_t)range.end.text, .character = range.end.character},
	};
}

// Before iOS 17 the system doesn't check this number.
static void *TsumugiTextIdentifier(void *query, CFIndex text) {
	return text < 0 ? NULL : TsumugiSystemTextIdentifier(query, text);
}

static BOOL TsumugiUsesOldPlaces(void) {
	static BOOL old;
	static dispatch_once_t once;
	dispatch_once(&once, ^{
		Ivar result = class_getInstanceVariable(objc_getClass("DDScannerResult"), "_coreResult");
		const char *type = result ? ivar_getTypeEncoding(result) : NULL;
		old = type && strstr(type, "{__DDQueryOffset=b32b32}");
	});

	return old;
}

void *TsumugiDetectionFunction(const char *name, void *symbol) {
	if (!strcmp(name, "DDResultGetQueryRangeForURLification") && TsumugiUsesOldPlaces()) {
		TsumugiSystemRangeForLink = symbol;
		return (void *)TsumugiRangeForLink;
	}

	if (!strcmp(name, "DDScanQueryGetFragmentMetaData") && TsumugiUsesOldPlaces()) {
		TsumugiSystemTextIdentifier = symbol;
		return (void *)TsumugiTextIdentifier;
	}

	return NULL;
}
