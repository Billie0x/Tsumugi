#pragma once

#import <Preferences/PSListController.h>
#import <Preferences/PSSpecifier.h>
#import <UIKit/UIKit.h>

#import "../Cells/TsumugiChoiceCell.h"
#import "../Cells/TsumugiDestructiveCell.h"
#import "../Cells/TsumugiTextCell.h"
#import "../Helpers/TsumugiStore.h"
#import "../Helpers/TsumugiText.h"

// What every page of the settings needs: rows, messages and saving.
@interface TsumugiListController : PSListController
// What was stored when the page last showed it.
@property (nonatomic, copy, readonly) NSDictionary<NSString *, id> *settings;

@property (nonatomic, copy, readonly) NSArray<PSSpecifier *> *rows;

- (PSSpecifier *)groupWithTitle:(NSString *)title footer:(NSString *)footer;
- (PSSpecifier *)rowWithTitle:(NSString *)title type:(PSCellType)type set:(SEL)set get:(SEL)get;
- (PSSpecifier *)buttonWithTitle:(NSString *)title action:(SEL)action;
- (PSSpecifier *)destructiveButtonWithTitle:(NSString *)title action:(SEL)action;

// Whether the user can change this row right now. Asked again after every change.
- (BOOL)isAvailable:(PSSpecifier *)specifier;

// Shows what is stored in the rows that are there, so a field that is being edited stays open.
- (void)refresh;

// Saves the settings and shows them, after a message if that didn't work.
- (void)store:(NSDictionary<NSString *, id> *)settings;
- (void)finishWith:(TsumugiAnswer)answer;

- (void)showTitle:(NSString *)title message:(NSString *)message;

// Cancelling shows what is stored, so a control goes back.
- (void)askWithTitle:(NSString *)title message:(NSString *)message action:(NSString *)action then:(void (^)(void))then;
@end
