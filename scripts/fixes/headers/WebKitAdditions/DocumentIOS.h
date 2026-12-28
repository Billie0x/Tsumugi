struct TouchEventRect;
WEBCORE_EXPORT void updateTouchEventRegions();
WEBCORE_EXPORT void setTouchEventRegionsNeedUpdate();
void addTouchEventListener(Node &);
void removeTouchEventListener(Node &, EventHandlerRemoval = EventHandlerRemoval::One);
void addTouchEventHandler(Node &);
void removeTouchEventHandler(Node &, EventHandlerRemoval = EventHandlerRemoval::One);
bool needsTouchEvents(Node &) const;
bool m_handlingTouchEvent{false};
#if defined(__arm64e__)
alignas(8) char m_applePrivateTouchState[112];
#else
alignas(8) char m_applePrivateTouchState[128];
#endif
void clearTouchEventHandlersAndListeners();
