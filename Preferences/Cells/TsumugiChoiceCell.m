#import "TsumugiChoiceCell.h"

static const CGFloat TsumugiChoiceCellGap = 6;
static const CGFloat TsumugiChoiceCellMargin = 11;
static const CGFloat TsumugiChoiceCellHeight = 44;

@implementation TsumugiChoiceCell {
	UIButton *_button;
}

- (instancetype)initWithStyle:(UITableViewCellStyle)style reuseIdentifier:(NSString *)reuseIdentifier specifier:(PSSpecifier *)specifier {
	self = [super initWithStyle:style reuseIdentifier:reuseIdentifier specifier:specifier];
	if (!self) return nil;

	self.selectionStyle = UITableViewCellSelectionStyleNone;

	// The arrow comes after the title, so the button is laid out from right to left.
	_button = [UIButton buttonWithType:UIButtonTypeSystem];
	_button.showsMenuAsPrimaryAction = YES;
	_button.contentHorizontalAlignment = UIControlContentHorizontalAlignmentRight;
	_button.semanticContentAttribute = UISemanticContentAttributeForceRightToLeft;
	_button.contentEdgeInsets = UIEdgeInsetsMake(TsumugiChoiceCellMargin, TsumugiChoiceCellGap, TsumugiChoiceCellMargin, 0);
	_button.titleEdgeInsets = UIEdgeInsetsMake(0, -TsumugiChoiceCellGap, 0, TsumugiChoiceCellGap);
	_button.titleLabel.font = [UIFont preferredFontForTextStyle:UIFontTextStyleBody];
	_button.titleLabel.adjustsFontForContentSizeCategory = YES;
	_button.tintColor = UIColor.secondaryLabelColor;

	UIImageSymbolConfiguration *size = [UIImageSymbolConfiguration configurationWithTextStyle:UIFontTextStyleFootnote];
	[_button setImage:[UIImage systemImageNamed:@"chevron.down" withConfiguration:size] forState:UIControlStateNormal];

	_button.translatesAutoresizingMaskIntoConstraints = NO;
	[self.contentView addSubview:_button];

	UILayoutGuide *margins = self.contentView.layoutMarginsGuide;
	[NSLayoutConstraint activateConstraints:@[
		[_button.topAnchor constraintEqualToAnchor:self.contentView.topAnchor],
		[_button.bottomAnchor constraintEqualToAnchor:self.contentView.bottomAnchor],
		[_button.leadingAnchor constraintEqualToAnchor:margins.leadingAnchor],
		[_button.trailingAnchor constraintEqualToAnchor:margins.trailingAnchor],
		[self.contentView.heightAnchor constraintGreaterThanOrEqualToConstant:TsumugiChoiceCellHeight],
	]];

	[self refreshCellContentsWithSpecifier:specifier];
	return self;
}

- (void)refreshCellContentsWithSpecifier:(PSSpecifier *)specifier {
	[super refreshCellContentsWithSpecifier:specifier];

	// The Settings app adds the value at the end of the row.
	self.detailTextLabel.text = nil;

	NSArray *values = [specifier propertyForKey:@"values"];
	NSArray<NSString *> *titles = [specifier propertyForKey:@"titles"];
	NSUInteger chosen = [values indexOfObject:[specifier performGetter]];
	__weak PSSpecifier *weakSpecifier = specifier;

	NSMutableArray<UIAction *> *actions = [NSMutableArray array];
	for (NSUInteger index = 0; index < values.count; index++) {
		UIAction *action = [UIAction actionWithTitle:titles[index] image:nil identifier:nil handler:^(UIAction *picked) {
			if (index != chosen) [weakSpecifier performSetterWithValue:values[index]];
		}];

		action.state = index == chosen ? UIMenuElementStateOn : UIMenuElementStateOff;
		[actions addObject:action];
	}
	_button.menu = [UIMenu menuWithTitle:@"" children:actions];

	// A system button fades a new title in, also when the row only gets drawn again.
	[UIView performWithoutAnimation:^{
		[self->_button setTitle:titles[chosen] forState:UIControlStateNormal];
		[self->_button layoutIfNeeded];
	}];

	self.cellEnabled = [[specifier propertyForKey:@"enabled"] boolValue];
}

- (void)setCellEnabled:(BOOL)enabled {
	[super setCellEnabled:enabled];
	_button.enabled = enabled;
}

@end
