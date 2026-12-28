#pragma once
#include "MouseRelatedEvent.h"
namespace WebCore {
class GestureEvent final : public MouseRelatedEvent
{
	WTF_MAKE_ISO_ALLOCATED(GestureEvent);

	public:
	static Ref<GestureEvent> createForBindings();
	virtual ~GestureEvent();

	private:
	GestureEvent();
	EventInterface eventInterface() const final;
	float m_scale{0};
	float m_rotation{0};
};
}  // namespace WebCore
