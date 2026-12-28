#pragma once
// Apple keeps this header to itself. The names are the ones WebKit's source uses; the values are checked against Apple's NetworkActivityTracker::complete.
#include <stdint.h>
#ifdef __OBJC__
	#import <Foundation/Foundation.h>
@protocol OS_nw_activity <NSObject>
@end
typedef NSObject<OS_nw_activity> *nw_activity_t;
#else
typedef struct nw_activity *nw_activity_t;
#endif
typedef int nw_activity_completion_reason_t;
enum { nw_activity_completion_reason_invalid = 0,
	nw_activity_completion_reason_none = 1,
	nw_activity_completion_reason_success = 2,
	nw_activity_completion_reason_failure = 3,
	nw_activity_completion_reason_cancelled = 4 };
extern "C" {
nw_activity_t nw_activity_create(uint32_t domain, uint32_t label);
void nw_activity_set_parent_activity(nw_activity_t, nw_activity_t parent);
void nw_activity_activate(nw_activity_t);
void nw_activity_complete_with_reason(nw_activity_t, nw_activity_completion_reason_t);
}
