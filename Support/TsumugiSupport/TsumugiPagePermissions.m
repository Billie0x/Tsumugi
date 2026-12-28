#import "TsumugiPagePermissions.h"

static os_unfair_lock TsumugiSettingsLock = OS_UNFAIR_LOCK_INIT;
static os_unfair_lock TsumugiFileLock = OS_UNFAIR_LOCK_INIT;
static NSDictionary<NSString *, id> *TsumugiSettings;
static TsumugiPermissions TsumugiTakenPermissions;

// Page processes live on when only a text changed, so the file is read again when it isn't the same one anymore.
static NSDictionary<NSString *, id> *TsumugiSettingsOnDisk(void) {
	static NSDictionary<NSString *, id> *settings;
	static struct stat known;

	NSString *folder = TsumugiSiblingPath(@"").stringByDeletingLastPathComponent;
	struct stat file = {0};
	lstat([folder stringByAppendingPathComponent:TSUMUGI_SETTINGS_FILE].fileSystemRepresentation, &file);

	os_unfair_lock_lock(&TsumugiFileLock);
	BOOL same = file.st_ino == known.st_ino && file.st_mtimespec.tv_sec == known.st_mtimespec.tv_sec && file.st_mtimespec.tv_nsec == known.st_mtimespec.tv_nsec;
	if (!settings || !same) {
		settings = TsumugiReadSettings(folder);
		known = file;
	}
	NSDictionary<NSString *, id> *latest = settings;
	os_unfair_lock_unlock(&TsumugiFileLock);

	return latest;
}

NSDictionary<NSString *, id> *TsumugiCurrentSettings(void) {
	os_unfair_lock_lock(&TsumugiSettingsLock);
	if (!TsumugiSettings) TsumugiSettings = TsumugiSettingsOnDisk();
	NSDictionary<NSString *, id> *settings = TsumugiSettings;
	os_unfair_lock_unlock(&TsumugiSettingsLock);

	return settings;
}

static BOOL TsumugiReadChanges(void) {
	NSDictionary<NSString *, id> *settings = TsumugiSettingsOnDisk();

	os_unfair_lock_lock(&TsumugiSettingsLock);
	BOOL changed = ![settings isEqualToDictionary:TsumugiSettings ?: @{}];
	TsumugiSettings = settings;
	os_unfair_lock_unlock(&TsumugiSettingsLock);

	return changed;
}

// A name with a dot at the end is the same website to a server and another one to WebKit, so a rule only takes permissions away there.
static TsumugiPermissions TsumugiWebsitePermissions(NSDictionary<NSString *, id> *settings, NSString *website, BOOL secure) {
	return TsumugiPermissionsFor(settings, website, secure && ![website hasSuffix:@"."]);
}

TsumugiPermissions TsumugiPermissionsForWebsite(CFStringRef website, bool secure) {
	return TsumugiWebsitePermissions(TsumugiCurrentSettings(), (__bridge NSString *)website, secure);
}

TsumugiPermissions TsumugiPermissionsForDomain(CFStringRef domain, bool secure) {
	return TsumugiStrictestPermissionsBelow(TsumugiCurrentSettings(), (__bridge NSString *)domain, secure);
}

TsumugiPermissions TsumugiStandardPermissions(void) {
	return TsumugiGeneralPermissions(TsumugiCurrentSettings());
}

TsumugiPermissions TsumugiPermissionsForEveryWebsite(void) {
	return TsumugiStrictestPermissions(TsumugiCurrentSettings());
}

CFStringRef TsumugiCopyUserAgentForWebsite(CFStringRef website) {
	NSDictionary<NSString *, NSString *> *chosen = TsumugiChosenUserAgentParts(TsumugiCurrentSettings(), (__bridge NSString *)website);
	if (!chosen.count) return NULL;

	NSMutableDictionary<NSString *, NSString *> *parts = [TsumugiOwnUserAgentParts((__bridge NSString *)website) mutableCopy];
	[parts addEntriesFromDictionary:chosen];
	return CFBridgingRetain(TsumugiUserAgentWithParts(parts));
}

CFStringRef TsumugiCopyIdentityForWebsite(CFStringRef website) {
	NSDictionary<NSString *, id> *settings = TsumugiCurrentSettings();
	NSMutableArray<NSString *> *texts = [NSMutableArray array];

	// A line of its own for each text, and one that no text can be where nothing changed.
	for (NSString *key in TsumugiIdentityKeys())
		[texts addObject:TsumugiIdentityFor(settings, (__bridge NSString *)website, key) ?: @"\t"];

	return CFBridgingRetain([texts componentsJoinedByString:@"\n"]);
}

bool TsumugiKnowsUserAgent(CFStringRef userAgent) {
	return TsumugiIsChosenUserAgent(TsumugiSettingsOnDisk(), (__bridge NSString *)userAgent);
}

static CFStringRef TsumugiCopyIdentity(NSString *key, CFStringRef website, CFStringRef userAgent) {
	NSDictionary<NSString *, id> *settings = TsumugiSettingsOnDisk();
	NSDictionary<NSString *, NSString *> *chosen = TsumugiChosenUserAgentParts(settings, (__bridge NSString *)website);
	if (chosen.count && !TsumugiHasUserAgentParts((__bridge NSString *)userAgent, chosen)) return NULL;

	return CFBridgingRetain(TsumugiIdentityFor(settings, (__bridge NSString *)website, key));
}

CFStringRef TsumugiCopyAppVersion(CFStringRef website, CFStringRef userAgent) {
	NSDictionary<NSString *, NSString *> *chosen = TsumugiChosenUserAgentParts(TsumugiSettingsOnDisk(), (__bridge NSString *)website);
	if (!TsumugiHasUserAgentParts((__bridge NSString *)userAgent, chosen)) return NULL;

	return CFBridgingRetain(TsumugiAppVersionFor((__bridge NSString *)userAgent));
}

CFStringRef TsumugiCopyPlatform(CFStringRef website, CFStringRef userAgent) {
	return TsumugiCopyIdentity(TSUMUGI_SETTING_PLATFORM, website, userAgent);
}

CFStringRef TsumugiCopyVendor(CFStringRef website, CFStringRef userAgent) {
	return TsumugiCopyIdentity(TSUMUGI_SETTING_VENDOR, website, userAgent);
}

void TsumugiWatchSettings(void (*changed)(void)) {
	static dispatch_once_t once;
	dispatch_once(&once, ^{
		TsumugiCurrentSettings();

		int token;
		notify_register_dispatch(TSUMUGI_SETTINGS_CHANGED, &token, dispatch_get_main_queue(), ^(int received) {
			if (TsumugiReadChanges()) changed();
		});
	});
}

BOOL TsumugiIsPageProcess(void) {
	return [NSProcessInfo.processInfo.processName containsString:@"WebContent"];
}

// JavaScriptCore takes its options from the environment when it is first used.
static void TsumugiApplyEngineOptions(TsumugiPermissions permissions) {
	TsumugiPermissions compiler = permissions & TSUMUGI_PERMISSION_COMPILER;

	for (NSString *option in @[@"JSC_useDFGJIT", @"JSC_useFTLJIT", @"JSC_useRegExpJIT"])
		setenv(option.UTF8String, compiler >= 2 ? "true" : "false", 1);

	setenv("JSC_useWebAssembly", compiler >= 3 ? "true" : "false", 1);
}

TsumugiPermissions TsumugiOwnPermissions(void) {
	return TsumugiTakenPermissions;
}

bool TsumugiMay(TsumugiPermissions permission) {
	static BOOL isPageProcess;
	static dispatch_once_t once;
	dispatch_once(&once, ^{
		isPageProcess = TsumugiIsPageProcess();
	});

	return !isPageProcess || (TsumugiTakenPermissions & permission) == permission;
}

bool TsumugiMayShowWebsite(CFStringRef website, bool secure) {
	if (!TsumugiTakenPermissions) return true;

	// The user may have changed something after this process read the file.
	TsumugiPermissions allowed = TsumugiWebsitePermissions(TsumugiSettingsOnDisk(), (__bridge NSString *)website, secure);
	return TsumugiStricter(TsumugiTakenPermissions, allowed) == TsumugiTakenPermissions;
}

// The app names the permissions, and the file that only root can change limits them. An app can't get more for a page than the user allowed somewhere.
void TsumugiTakePermissions(xpc_object_t startMessage) {
	xpc_object_t extra = xpc_dictionary_get_value(startMessage, "extra-initialization-data");
	const char *text = extra && xpc_get_type(extra) == XPC_TYPE_DICTIONARY ? xpc_dictionary_get_string(extra, "tsumugi-permissions") : NULL;

	TsumugiTakenPermissions = text ? TsumugiStricter((TsumugiPermissions)strtoul(text, NULL, 10), TsumugiLoosestPermissions(TsumugiCurrentSettings())) : 0;
	TsumugiApplyEngineOptions(TsumugiTakenPermissions);
}

__attribute__((constructor)) static void TsumugiPagePermissionsStart(void) {
	if (TsumugiIsPageProcess()) TsumugiApplyEngineOptions(0);
}
