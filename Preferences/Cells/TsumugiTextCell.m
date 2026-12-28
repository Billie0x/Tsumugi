#import "TsumugiTextCell.h"

static const CGFloat TsumugiTextCellGap = 2;

@implementation TsumugiTextCell {
	UILabel *_caption;
	UITextView *_field;
}

- (instancetype)initWithStyle:(UITableViewCellStyle)style reuseIdentifier:(NSString *)reuseIdentifier specifier:(PSSpecifier *)specifier {
	self = [super initWithStyle:style reuseIdentifier:reuseIdentifier specifier:specifier];
	if (!self) return nil;

	_caption = [[UILabel alloc] init];
	_caption.font = [UIFont preferredFontForTextStyle:UIFontTextStyleFootnote];
	_caption.adjustsFontForContentSizeCategory = YES;
	_caption.numberOfLines = 0;
	_caption.isAccessibilityElement = NO;

	_field = [[UITextView alloc] init];
	_field.backgroundColor = UIColor.clearColor;
	_field.font = [UIFont preferredFontForTextStyle:UIFontTextStyleBody];
	_field.adjustsFontForContentSizeCategory = YES;
	_field.scrollEnabled = NO;
	_field.textContainerInset = UIEdgeInsetsZero;
	_field.textContainer.lineFragmentPadding = 0;
	_field.accessibilityLabel = specifier.name;

	_field.keyboardType = UIKeyboardTypeASCIICapable;
	_field.returnKeyType = UIReturnKeyDone;
	_field.autocapitalizationType = UITextAutocapitalizationTypeNone;
	_field.autocorrectionType = UITextAutocorrectionTypeNo;
	_field.spellCheckingType = UITextSpellCheckingTypeNo;
	_field.smartQuotesType = UITextSmartQuotesTypeNo;
	_field.smartDashesType = UITextSmartDashesTypeNo;
	_field.smartInsertDeleteType = UITextSmartInsertDeleteTypeNo;

	UIStackView *rows = [[UIStackView alloc] initWithArrangedSubviews:@[_caption, _field]];
	rows.axis = UILayoutConstraintAxisVertical;
	rows.spacing = TsumugiTextCellGap;
	rows.translatesAutoresizingMaskIntoConstraints = NO;
	[self.contentView addSubview:rows];

	UILayoutGuide *margins = self.contentView.layoutMarginsGuide;
	[NSLayoutConstraint activateConstraints:@[
		[rows.leadingAnchor constraintEqualToAnchor:margins.leadingAnchor],
		[rows.trailingAnchor constraintEqualToAnchor:margins.trailingAnchor],
		[rows.topAnchor constraintEqualToAnchor:margins.topAnchor],
		[rows.bottomAnchor constraintEqualToAnchor:margins.bottomAnchor],
	]];

	[self refreshCellContentsWithSpecifier:specifier];
	return self;
}

- (void)refreshCellContentsWithSpecifier:(PSSpecifier *)specifier {
	[super refreshCellContentsWithSpecifier:specifier];

	// The Settings app adds its own title and value.
	self.textLabel.hidden = YES;
	self.detailTextLabel.text = nil;
	self.selectionStyle = UITableViewCellSelectionStyleNone;

	_caption.text = specifier.name;
	_field.delegate = specifier.target;
	if (!_field.isFirstResponder) _field.text = [specifier performGetter];
	self.cellEnabled = [[specifier propertyForKey:@"enabled"] boolValue];
}

- (UIView *)hitTest:(CGPoint)point withEvent:(UIEvent *)event {
	UIView *view = [super hitTest:point withEvent:event];
	return view && _field.editable ? _field : view;
}

- (void)setCellEnabled:(BOOL)enabled {
	[super setCellEnabled:enabled];
	_field.editable = enabled;
	_field.textColor = enabled ? UIColor.labelColor : UIColor.tertiaryLabelColor;
	_caption.textColor = enabled ? UIColor.secondaryLabelColor : UIColor.tertiaryLabelColor;
}

@end

PSSpecifier *TsumugiSpecifierOfField(UITextView *field) {
	UIView *view = field;
	while (view && ![view isKindOfClass:TsumugiTextCell.class]) view = view.superview;
	return ((TsumugiTextCell *)view).specifier;
}
