#include "MouseRelatedEvent.h"
#include "PlatformTouchEventIOS.h"
#include "TouchList.h"
namespace WebCore {
class TouchEvent : public MouseRelatedEvent
{
	public:
	TouchList *touches() const;
	TouchList *targetTouches() const;
	TouchList *changedTouches() const;
};
}  // namespace WebCore
SPECIALIZE_TYPE_TRAITS_EVENT(TouchEvent)
