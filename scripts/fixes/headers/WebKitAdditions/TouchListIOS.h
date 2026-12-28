#include "Touch.h"
#include <wtf/FixedVector.h>
#include <wtf/Vector.h>
namespace WebCore {
class TouchList : public RefCounted<TouchList>
{
	public:
	static Ref<TouchList> create();
	unsigned length() const;
	Touch *item(unsigned);
	const Touch *item(unsigned) const;
	void append(Ref<Touch> &&);

	private:
	Vector<Ref<Touch>> m_values;
};
}  // namespace WebCore
