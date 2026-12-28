#pragma once

#import <Preferences/PSSpecifier.h>
#import <UIKit/UIKit.h>

// A title above a text the user can change. The row grows with the text. The specifier's target gets the field's messages.
@interface TsumugiTextCell : PSTableCell
@end

// The specifier of the row that a field is in.
PSSpecifier *TsumugiSpecifierOfField(UITextView *field);
