#import "TsumugiDestructiveCell.h"

@implementation TsumugiDestructiveCell

- (void)layoutSubviews {
	[super layoutSubviews];
	self.textLabel.textColor = self.cellEnabled ? UIColor.systemRedColor : UIColor.tertiaryLabelColor;
}

@end
