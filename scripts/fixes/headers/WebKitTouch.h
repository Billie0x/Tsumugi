#pragma once
// Apple keeps this class to itself. An empty stand-in lets WebPage.cpp compile so that its calls can be looked at; code that uses it is never taken.
#include <WebCore/PlatformEvent.h>
namespace WebCore {
class PlatformTouchEvent : public PlatformEvent
{
};
}  // namespace WebCore
