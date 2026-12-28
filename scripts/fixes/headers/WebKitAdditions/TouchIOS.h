// Stand-in for Apple's private header, only what the public code needs to compile.
#include "EventTarget.h"
#include "LayoutPoint.h"
#include <wtf/RefCounted.h>
#include <wtf/RefPtr.h>
namespace WebCore {
class WindowProxy;
class Touch : public RefCounted<Touch>
{
	public:
	EventTarget *target() const;
	void updateLocation(double, double, double, double);
	Ref<Touch> cloneWithNewTarget(EventTarget *) const;
};
}  // namespace WebCore
