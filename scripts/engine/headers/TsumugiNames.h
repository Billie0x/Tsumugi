#pragma once

// Every file of the engine includes this first. These functions go to TsumugiSupport and TsumugiOld, like the calls in Apple's converted libraries.
#ifndef __ASSEMBLER__
	#pragma redefine_extname dlopen _TsumugiOpenLibrary
	#pragma redefine_extname dlsym _TsumugiFindSymbol
	#pragma redefine_extname dyld_program_sdk_at_least _TsumugiProgramSDKAtLeast
	#pragma redefine_extname mach_port_get_refs _TsumugiPortReferences
	#pragma redefine_extname pthread_key_init_np _TsumugiThreadKeyInit

	// The pragma has no effect on this one, because the compiler knows it in Objective-C++.
	#define objc_getClass TsumugiFindClass
#endif
