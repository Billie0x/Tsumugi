// Runs in every page before its own scripts when Tsumugi's WebKit can't be used on iOS 17. It adds functions that iOS 17.0 to 17.6 may lack and that websites call without checking. What the page already has is left alone.
(() => {
	'use strict';

	const add = (target, name, value) => {
		if (target && !(name in target)) Object.defineProperty(target, name, { value, writable: true, enumerable: false, configurable: true });
	};

	const needsFunction = value => {
		if (typeof value !== 'function') throw new TypeError(`${String(value)} is not a function`);
	};

	// The methods are written this way so that they can't be called with "new" and have the right names.
	const { withResolvers, try: promiseTry } = {
		withResolvers() {
			let resolve, reject;
			const promise = new this((yes, no) => {
				resolve = yes;
				reject = no;
			});
			return { promise, resolve, reject };
		},
		try(callback, ...values) {
			return new this(resolve => resolve(callback(...values)));
		},
	};
	add(Promise, 'withResolvers', withResolvers);
	add(Promise, 'try', promiseTry);

	const { objectGroupBy, mapGroupBy } = {
		objectGroupBy(items, callback) {
			needsFunction(callback);
			const groups = Object.create(null);
			let index = 0;
			for (const item of items) {
				const key = callback(item, index++);
				const name = typeof key === 'symbol' ? key : `${key}`;
				if (name in groups) groups[name].push(item);
				else groups[name] = [item];
			}
			return groups;
		},
		mapGroupBy(items, callback) {
			needsFunction(callback);
			const groups = new Map();
			let index = 0;
			for (const item of items) {
				const key = callback(item, index++);
				if (groups.has(key)) groups.get(key).push(item);
				else groups.set(key, [item]);
			}
			return groups;
		},
	};
	add(Object, 'groupBy', objectGroupBy);
	add(Map, 'groupBy', mapGroupBy);

	const { parse } = {
		parse(url, base) {
			try {
				return new URL(url, base);
			} catch {
				return null;
			}
		},
	};
	add(globalThis.URL, 'parse', parse);

	const { any } = {
		any(signals) {
			const all = [...signals];
			const controller = new AbortController();
			const aborted = all.find(signal => signal.aborted);
			if (aborted) {
				controller.abort(aborted.reason);
				return controller.signal;
			}

			const stop = event => {
				for (const signal of all) signal.removeEventListener('abort', stop);
				controller.abort(event.target.reason);
			};
			for (const signal of all) signal.addEventListener('abort', stop);
			return controller.signal;
		},
	};
	add(globalThis.AbortSignal, 'any', any);

	const { bytes } = {
		async bytes() {
			return new Uint8Array(await this.arrayBuffer());
		},
	};
	for (const type of [globalThis.Blob, globalThis.Request, globalThis.Response]) add(type?.prototype, 'bytes', bytes);

	if (globalThis.Element) {
		const { checkVisibility } = {
			checkVisibility(options = {}) {
				if (!this.isConnected) return false;

				const own = getComputedStyle(this);
				if (own.display === 'contents') return false;
				if ((options.checkVisibilityCSS || options.visibilityProperty) && own.visibility !== 'visible') return false;

				for (let element = this, child = null; element; child = element, element = element.assignedSlot ?? element.parentElement ?? element.getRootNode().host) {
					const style = getComputedStyle(element);
					if (style.display === 'none') return false;
					if ((options.checkOpacity || options.opacityProperty) && Number(style.opacity) === 0) return false;
					if (!child) continue;

					if (style.contentVisibility === 'hidden') return false;
					// A closed <details> only shows its first <summary>.
					if (element.localName === 'details' && !element.open && child !== element.querySelector(':scope > summary')) return false;
				}
				return true;
			},
		};
		add(Element.prototype, 'checkVisibility', checkVisibility);
	}

	if (globalThis.window && !('requestIdleCallback' in globalThis)) {
		const { requestIdleCallback, cancelIdleCallback } = {
			requestIdleCallback(callback) {
				needsFunction(callback);
				return setTimeout(() => {
					const start = performance.now();
					callback({ didTimeout: false, timeRemaining: () => Math.max(0, 50 - (performance.now() - start)) });
				}, 1);
			},
			cancelIdleCallback(id) {
				clearTimeout(id);
			},
		};
		add(globalThis, 'requestIdleCallback', requestIdleCallback);
		add(globalThis, 'cancelIdleCallback', cancelIdleCallback);
	}

	const iterators = Object.getPrototypeOf(Object.getPrototypeOf([][Symbol.iterator]()));
	const count = value => {
		const number = Number(value);
		if (Number.isNaN(number) || Math.trunc(number) < 0) throw new RangeError(`${String(value)} must be positive`);
		return Math.trunc(number);
	};
	// Goes on where the iterator is, and closes it when the loop ends early.
	const rest = iterator => {
		const { next } = iterator;
		return {
			[Symbol.iterator]: () => ({
				next: () => next.call(iterator),
				return: value => {
					iterator.return?.();
					return { value, done: true };
				},
			}),
		};
	};
	const run = {
		*map(items, callback) {
			let index = 0;
			for (const item of items) yield callback(item, index++);
		},
		*filter(items, callback) {
			let index = 0;
			for (const item of items) if (callback(item, index++)) yield item;
		},
		*take(items, left) {
			if (!left) {
				items[Symbol.iterator]().return();
				return;
			}
			for (const item of items) {
				yield item;
				if (!--left) return;
			}
		},
		*drop(items, left) {
			for (const item of items) {
				if (left) left--;
				else yield item;
			}
		},
		*flatMap(items, callback) {
			let index = 0;
			for (const item of items) {
				const inner = callback(item, index++);
				if (Object(inner) !== inner) throw new TypeError(`${String(inner)} is not an object`);
				yield* inner[Symbol.iterator] ? inner : rest(inner);
			}
		},
	};
	const helpers = {
		map(callback) {
			needsFunction(callback);
			return run.map(rest(this), callback);
		},
		filter(callback) {
			needsFunction(callback);
			return run.filter(rest(this), callback);
		},
		take(limit) {
			return run.take(rest(this), count(limit));
		},
		drop(limit) {
			return run.drop(rest(this), count(limit));
		},
		flatMap(callback) {
			needsFunction(callback);
			return run.flatMap(rest(this), callback);
		},
		reduce(callback, ...initial) {
			needsFunction(callback);
			let index = 0, started = initial.length > 0, result = initial[0];
			for (const item of rest(this)) {
				result = started ? callback(result, item, index) : item;
				started = true;
				index++;
			}
			if (!started) throw new TypeError('Reduce of empty iterator with no initial value');
			return result;
		},
		toArray() {
			return [...rest(this)];
		},
		forEach(callback) {
			needsFunction(callback);
			let index = 0;
			for (const item of rest(this)) callback(item, index++);
		},
		some(callback) {
			needsFunction(callback);
			let index = 0;
			for (const item of rest(this)) if (callback(item, index++)) return true;
			return false;
		},
		every(callback) {
			needsFunction(callback);
			let index = 0;
			for (const item of rest(this)) if (!callback(item, index++)) return false;
			return true;
		},
		find(callback) {
			needsFunction(callback);
			let index = 0;
			for (const item of rest(this)) if (callback(item, index++)) return item;
			return undefined;
		},
	};
	for (const name of Object.keys(helpers)) add(iterators, name, helpers[name]);

	if (!('Iterator' in globalThis)) {
		const Iterator = function Iterator() {
			if (!new.target || new.target === Iterator) throw new TypeError('Iterator is an abstract class');
		};
		Object.defineProperty(Iterator, 'prototype', { value: iterators, writable: false });
		add(globalThis, 'Iterator', Iterator);
		const { from } = {
			from(value) {
				const iterator = value[Symbol.iterator] ? value[Symbol.iterator]() : value;
				return iterators.isPrototypeOf(iterator) ? iterator : run.drop(rest(iterator), 0);
			},
		};
		add(Iterator, 'from', from);
	}
})();
