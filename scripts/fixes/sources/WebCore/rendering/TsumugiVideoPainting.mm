#include "config.h"

// Waiting for a frame is only open to the class itself.
#define private public
#include "MediaPlayerPrivateAVFoundationObjC.h"
#undef private

#include "PaintInfo.h"
#include "RenderVideo.h"
#include <wtf/SetForScope.h>

namespace WebCore {

static bool videoIsBeingPainted;

void originalPaintVideo(RenderVideo &, PaintInfo &, const LayoutPoint &) asm("__TsumugiOriginal__ZN7WebCore11RenderVideo13paintReplacedERNS_9PaintInfoERKNS_11LayoutPointE");
__attribute__((visibility("default"))) void paintVideo(RenderVideo &, PaintInfo &, const LayoutPoint &) asm("__ZN7WebCore11RenderVideo13paintReplacedERNS_9PaintInfoERKNS_11LayoutPointE");

void paintVideo(RenderVideo &video, PaintInfo &paintInfo, const LayoutPoint &paintOffset) {
	SetForScope painting(videoIsBeingPainted, true);
	originalPaintVideo(video, paintInfo, paintOffset);
}

using FrameResult = MediaPlayerPrivateAVFoundationObjC::UpdateResult;

FrameResult originalWaitForFrame(MediaPlayerPrivateAVFoundationObjC &) asm("__TsumugiOriginal__ZN7WebCore34MediaPlayerPrivateAVFoundationObjC37waitForVideoOutputMediaDataWillChangeEv");
__attribute__((visibility("default"))) FrameResult waitForFrame(MediaPlayerPrivateAVFoundationObjC &) asm("__ZN7WebCore34MediaPlayerPrivateAVFoundationObjC37waitForVideoOutputMediaDataWillChangeEv");

// WebKit lets the page go on while it waits. A page that lays itself out while it is being painted is ended, so there the frame is left out.
FrameResult waitForFrame(MediaPlayerPrivateAVFoundationObjC &player) {
	if (videoIsBeingPainted)
		return FrameResult::Failed;
	return originalWaitForFrame(player);
}

}  // namespace WebCore
