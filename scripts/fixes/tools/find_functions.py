"""usage: find_functions.py LIBRARY WORK   works out which functions our patches have to replace and writes functions/LIBRARY-CHIP.txt

1. Every file that a patch edits is compiled with and without the edit. A function whose code differs is a changed function.
2. The callers of a changed function are looked up in the unedited objects of the whole library. A caller that makes no such
   call in Apple's file has the old code built in, so it is replaced as well, and then its own callers are looked at.
3. What the new code refers to is looked up by name. What Apple's file has no separate copy of becomes a helper.
All of our code comes from the patched source, also from files that no patch edits, because they may use an edited header.

functions/exceptions.txt has what this cannot see. Lines with "own" come from check_arguments.py and stay in the lists.
WORK/reports/LIBRARY-CHIP.txt shows how Apple's version of every replaced function differs from our unedited one. A big
difference can mean that Apple changed the function too, so read it before you add a patch."""
import collections, functools, glob, os, re, struct, subprocess, sys
from add_functions import FunctionAdder, read_list
from callers import Callers
from changed_functions import changed_functions
from converted_library import ConvertedLibrary, exported_names
from object_file import CALL, ObjectFile, UNNAMED, WEAK

FIXES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CHIPS = 'arm64', 'arm64e'


def readable(symbols):
    symbols = list(symbols)
    result = subprocess.run(['xcrun', 'c++filt', '-_'], input='\n'.join(symbols), capture_output=True, text=True).stdout.split('\n')
    return dict(zip(symbols, result))


@functools.lru_cache(None)
def short(symbol):
    return re.sub(r'\(.*', '', readable([symbol])[symbol])[-120:]


class Objects:
    """the compiled files of one library, named after their source: TREE/LIBRARY/PATH"""

    def __init__(self, library, work):
        self.library = library
        self.work = work

        self.edited, self.headers = [], []
        for patch, folder in (library, ''), (f'{library}-generated', 'generated/'):
            for path in self.patched(patch):
                (self.headers if path.endswith('.h') else self.edited).append(f'{library}/{folder}{path}')

        folder = f'{FIXES}/sources/{library}/'
        self.new = [library + '/' + path[len(folder):] for path in glob.glob(f'{folder}**/*.*', recursive=True)]

        self.whole_library = self.unedited_objects()
        self.read_symbols()

    def patched(self, patch):
        path = f'{FIXES}/patches/{patch}.patch'
        if os.path.exists(path):
            root = r'(?:Source/(?:ThirdParty/)?\w+/)?'
            yield from re.findall(rf'^\+\+\+ b/{root}(\S+)', open(path).read(), re.M)

    def unedited_objects(self):
        folder = f'{self.work}/objects/arm64/'
        paths = glob.glob(f'{folder}original/{self.library}/**/*.o', recursive=True)
        sources = [path[len(folder):-2] for path in paths]
        return sorted(sources, key=lambda source: (self.stem(source), source))

    @staticmethod
    def stem(source):
        return os.path.basename(source).rsplit('.', 1)[0]

    def read_symbols(self):
        """symbol -> the unedited files that mention it, that define it for everyone, and that define it for themselves"""
        self.mentions, self.shared, self.private = {}, {}, {}
        for source in self.whole_library:
            file = ObjectFile(f'{self.work}/objects/arm64/{source}.o')
            for symbol in file.symbols:
                self.mentions.setdefault(symbol.name, []).append(source)
            for symbol in file.defined.values():
                (self.shared if symbol.external else self.private).setdefault(symbol.name, []).append(source)

    def path(self, chip, source):
        return f'{self.work}/objects/{chip}/{source}.o'

    @functools.lru_cache(600)
    def load(self, chip, source):
        if not os.path.exists(self.path(chip, source)):
            self.compile([(chip, source)])
        file = ObjectFile(self.path(chip, source))
        file.source = source
        return file

    @functools.lru_cache(600)
    def users(self, source):
        return self.load('arm64', source).users()

    def compile(self, jobs):
        missing = [f'{chip} {source}\n' for chip, source in dict.fromkeys(jobs) if not os.path.exists(self.path(chip, source))]
        environment = {**os.environ, 'FIXES_FOLDER': self.work}
        cores = str(max(1, os.cpu_count() * 3 // 4))
        result = subprocess.run(['xargs', '-P', cores, '-L', '1', f'{FIXES}/compile.sh'], input=''.join(missing), text=True, env=environment)
        if missing and result.returncode:
            raise SystemExit('some files did not compile')

    def versions(self, path):
        """the trees that have a source file"""
        return ['fixed'] if path in self.new else ['original', 'fixed']

    @staticmethod
    def fixed(source):
        """our version of a file. One that no patch edits can still use an edited header."""
        return 'fixed/' + source.split('/', 1)[1]


class FunctionFinder:
    def __init__(self, library, work):
        self.library = library
        self.objects = Objects(library, work)
        self.apple = {chip: ConvertedLibrary(f'{work}/converted/16/Tsumugi{library}.{chip}.dylib', f'{work}/names/16/{library}-{chip}.txt') for chip in CHIPS}
        self.replaced = {chip: {} for chip in CHIPS}
        self.reasons = {}
        self.read_exceptions()

    def read_exceptions(self):
        self.kept = {chip: set() for chip in CHIPS}
        self.added, self.wrapped = {}, {}
        for word, *rest in read_list('exceptions.txt'):
            if word == 'keep':
                self.kept[rest[0]].add(rest[1])
            elif word == 'uses':
                self.objects.edited += [path for path in rest if path.startswith(f'{self.library}/')]
            elif rest[1].startswith(f'fixed/{self.library}/'):
                (self.added if word == 'add' else self.wrapped)[rest[0]] = rest[1]

    def is_separate(self, chip, symbol):
        """whether Apple's file has this function under its own name"""
        return symbol in self.apple[chip].names and not UNNAMED.search(symbol)

    def find_changed(self):
        objects = self.objects
        objects.compile((chip, f'{tree}/{path}') for path in objects.edited for chip in CHIPS for tree in ('original', 'fixed'))

        self.changed, self.new = {}, {}
        for chip in CHIPS:
            for path in objects.edited:
                before, after = objects.load(chip, f'original/{path}'), objects.load(chip, f'fixed/{path}')
                for symbol in changed_functions(before, after):
                    self.changed.setdefault(symbol, f'fixed/{path}')
                for symbol in after.defined.values():
                    if symbol.external and symbol.name not in before.defined:
                        self.new.setdefault(symbol.name, f'fixed/{path}')

        self.changed.update(self.added)
        for symbol, source in list(self.changed.items()):
            if self.changed_by_neighbours(symbol, source):
                print('  same source, compiled differently:', short(symbol))
                del self.changed[symbol]

    def changed_by_neighbours(self, symbol, source):
        """a small shared function can come out differently because of what stands around it, but then an unedited file has it too"""
        found = self.objects.load('arm64', source).defined.get(symbol)
        if not found or not found.description & WEAK:
            return False

        unedited = (other for other in self.objects.shared.get(symbol, ()) if other.split('/', 1)[1] not in self.objects.edited)
        return any(self.objects.load('arm64', other).is_function(symbol) for other in unedited)

    def is_private(self, symbol, source):
        """a static function or variable: other files may use the same name for something else"""
        path = source.split('/', 1)[1]
        for version in f'original/{path}', f'fixed/{path}':
            if os.path.exists(self.objects.path('arm64', version)):
                file = self.objects.load('arm64', version)
                if symbol in file.defined:
                    return not file.defined[symbol].external
        return False

    def users(self, symbol, source):
        """(function or data, the unedited file it is in, whether it calls SYMBOL)"""
        path = source.split('/', 1)[1]
        local = UNNAMED.search(symbol) or symbol.startswith(('l_', 'lC', '__ZL')) or self.is_private(symbol, source)
        for place in [f'original/{path}'] if local else self.objects.mentions.get(symbol, ()):
            version = place
            if UNNAMED.search(symbol) and symbol in self.changed:
                version = f'fixed/{path}'
            if os.path.exists(self.objects.path('arm64', version)):
                for user, calls in self.objects.users(version).get(symbol, {}).items():
                    yield user, version, calls

    def follow(self, chip):
        """finds the callers that have a changed function built in"""
        replaced, kept = self.replaced[chip], self.kept[chip]
        waiting, seen = collections.deque(), set()
        for symbol, source in self.changed.items():
            if symbol in kept or source.split('/', 1)[1] in kept:
                continue
            if self.is_separate(chip, symbol):
                replaced[symbol] = source
            waiting.append((symbol, source, symbol))

        while waiting:
            symbol, source, root = waiting.popleft()
            if (symbol, root) in seen:
                continue
            seen.add((symbol, root))

            separate = self.is_separate(chip, symbol)
            for user, place, calls in self.users(symbol, source):
                # an address that is only passed on keeps working, because the old function leads to the new one
                if user == symbol or separate and not calls:
                    continue

                file = self.objects.load('arm64', place)
                if not file.is_function(user) or not self.is_separate(chip, user):
                    if not separate or file.is_function(user):
                        waiting.append((user, place, root))
                    continue
                if user in replaced or user in kept or self.still_calls(chip, file, user, (symbol, root)):
                    continue

                replaced[user] = self.objects.fixed(place)
                waiting.append((user, place, user))
                print(f'  built in ({chip}): {short(user)}  has  {short(root)}')

    def still_calls(self, chip, file, user, targets):
        """whether Apple's version of USER calls one of the targets, directly or through a small function that ours has built in"""
        library = self.apple[chip]
        if not library.only_name(user):
            return False

        goal = {library.names[symbol] for symbol in targets if self.is_separate(chip, symbol)}
        calls = self.calls(chip, user)
        if calls & goal:
            return True

        ours = {library.names[symbol.name] for symbol in file.calls(user) if symbol.name in library.names}
        for start in calls - ours:
            reached = {start}
            for _ in range(3):
                if reached & goal:
                    return True
                names = [library.names_at[address][0] for address in reached]
                small = [name for name in names if library.only_name(name) and len(library.body(name)[1]) < 1600]
                reached = set().union(*(self.calls(chip, name) for name in small))
        return False

    @functools.lru_cache(None)
    def calls(self, chip, symbol):
        return self.apple[chip].calls(symbol)

    def own_copies(self, chip):
        """what check_arguments.py decided: symbol -> source"""
        return {symbol: self.objects.fixed(source) for word, symbol, source in read_list(f'{self.library}-{chip}.txt') if word == 'own'}

    def write_list(self, chip):
        own = self.own_copies(chip)
        order = lambda symbol: (Objects.stem(self.replaced[chip][symbol]), symbol)
        replaced = {symbol: self.replaced[chip][symbol] for symbol in sorted(self.replaced[chip], key=order)}
        replaced.update(self.wrapped)
        sources = {source.split('/', 1)[1] for source in replaced.values()}
        jobs = [(other, f'{tree}/{path}') for path in sources for other in CHIPS for tree in self.objects.versions(path)]

        # most of the last list is needed again, and one call compiles side by side
        known = {*self.objects.whole_library, *(f'original/{path}' for path in self.objects.new)}
        listed_before = {source.split('/', 1)[1] for *_, source in read_list(f'{self.library}-{chip}.txt')}
        self.objects.compile(jobs + [(chip, f'fixed/{path}') for path in listed_before if f'original/{path}' in known])

        left = own.keys() & replaced.keys()
        for symbol in left:
            own[symbol] = replaced.pop(symbol)

        while True:
            search = HelperSearch(self, chip, replaced, own)
            search.collect()
            more = self.ways_to_old_code(chip, left, replaced, search.from_apple) - own.keys()
            if not more:
                break
            for symbol in more:
                print(f'  leads to old code ({chip}): {short(symbol)}')
                own[symbol] = self.objects.fixed(self.objects.shared.get(symbol, self.objects.private.get(symbol))[0])

        problems = list(search.problems())
        if problems:
            raise SystemExit('\n'.join(problems))

        rows = [('replace', symbol, source) for symbol, source in replaced.items()]
        rows += sorted((('own', symbol, source) for symbol, source in {**own, **search.own}.items()), key=lambda row: (row[2], row[1]))
        rows += sorted((('helper', symbol, source) for symbol, source in search.helpers.items()), key=lambda row: (row[2], row[1]))
        with open(f'{FIXES}/functions/{self.library}-{chip}.txt', 'w') as out:
            out.writelines(' '.join(row) + '\n' for row in rows)
        print(self.library, chip, dict(collections.Counter(row[0] for row in rows)))
        self.report(chip, replaced)

    def ways_to_old_code(self, chip, left, replaced, called):
        """LEFT are changed functions whose old version stays in Apple's file, because ours takes its arguments in another way.
        Our code may not call anything of Apple's that leads there, so all functions on such a way need a copy of our own."""
        if not left:
            return set()
        library = self.apple[chip]
        callers, exported = Callers(library), exported_names(library.path)

        leading, waiting = set(), list(left)
        while waiting:
            symbol = waiting.pop()
            found = callers.names(symbol) - {symbol}
            if symbol in exported or library.names[symbol] in callers.held or not found:
                raise SystemExit(f"Apple's code still uses the old version of a changed function through {short(symbol)}")
            found -= replaced.keys() | leading
            leading |= found
            waiting += found

        ways, waiting = set(), list(leading & called)
        while waiting:
            symbol = waiting.pop()
            if symbol not in ways:
                ways.add(symbol)
                waiting += {library.names_at[address][0] for address in library.calls(symbol) if address in library.names_at} & leading
        return ways

    def report(self, chip, replaced):
        """how Apple's functions differ from our unedited ones, the least alike first"""
        library, rows = self.apple[chip], []
        for symbol, source in replaced.items():
            others = [short(name) for name in library.names_at[library.names[symbol]] if name != symbol]
            if others:
                print(f'  {short(symbol)} has the same place as {", ".join(others[:4])}')

            path = f'original/{source.split("/", 1)[1]}'
            if os.path.exists(self.objects.path(chip, path)) and symbol in self.objects.load(chip, path).defined:
                rows.append((*compare(library, self.objects.load(chip, path), symbol), symbol, source))

        os.makedirs(f'{self.objects.work}/reports', exist_ok=True)
        with open(f'{self.objects.work}/reports/{self.library}-{chip}.txt', 'w') as out:
            for alike, theirs, ours, symbol, source in sorted(rows, key=lambda row: row[0]):
                out.write(f'{alike:.2f} {short(symbol)}  [{source}]\n   only Apple: {listed(theirs)}\n   only ours:  {listed(ours)}\n')


class HelperSearch(FunctionAdder):
    """goes through everything the new code needs, as add_functions.py does, and finds a file for what Apple's library has no copy of"""

    def __init__(self, finder, chip, replaced, own):
        super().__init__(finder.library, chip, finder.apple[chip], f'{finder.objects.work}/objects')
        self.finder = finder
        self.replaced = list(replaced)
        self.sources = dict(replaced)
        self.decided = own
        self.own, self.helpers, self.from_apple = {}, {}, set()
        self.files = list(dict.fromkeys([*replaced.values(), *own.values()]))

    def object(self, source):
        return self.finder.objects.load(self.chip, source)

    def target(self, file, symbol):
        name = symbol.name
        if name not in self.sources and not self.is_local(name) and name in self.library.names:
            here = file.defined.get(name)
            if name in self.decided:
                self.own[name] = self.sources[name] = file.source if here else self.decided[name]
            elif here and not here.external and self.library.only_name(name) and self.is_from_elsewhere(file, name):
                self.own[name] = self.sources[name] = file.source

        found = super().target(file, symbol)
        if found[0] == 'apple' and name in self.library.names:
            self.from_apple.add(name)
        return found

    def find_missing(self, name):
        source = self.provider(name)
        if not source:
            return super().find_missing(name)

        self.helpers[name] = self.sources[name] = source
        return 'piece', self.take(self.object(source), name)

    def provider(self, name):
        for source in self.files:
            found = self.object(source).defined.get(name)
            if found and found.external:
                return source

        finder = self.finder
        source = finder.changed.get(name) or finder.new.get(name)
        if source:
            return source
        return next((finder.objects.fixed(source) for source in finder.objects.shared.get(name, ())), None)

    def is_from_elsewhere(self, file, name):
        """two source files can have a private function of the same name; the ones around it tell whose Apple's file has"""
        path = file.source.split('/', 1)[1]
        files = {source.split('/', 1)[1] for source in self.finder.objects.private.get(name, ())} | {path}
        if len(files) < 2:
            return False

        library, private = self.library, self.finder.objects.private
        index = library.addresses.index(library.names[name])
        around = library.addresses[max(0, index - 12):index] + library.addresses[index + 1:index + 13]
        votes = {}
        for other in files:
            defined = self.finder.objects.load('arm64', f'original/{other}').defined
            names = (library.names_at[address][0] for address in around)
            votes[other] = sum(neighbour in defined and self.only_in(neighbour, f'original/{other}') for neighbour in names)

        best = max(votes.values())
        return not best or votes[path] < best or list(votes.values()).count(best) > 1

    def only_in(self, name, source):
        """whether a neighbour tells anything, which a name that many files have does not"""
        objects = self.finder.objects
        if name in objects.private:
            return len(objects.private[name]) == 1
        return objects.shared.get(name, [None])[0] == source


def features(words, called):
    """the calls, field offsets and constants of a function; the registers don't matter"""
    found = collections.Counter()
    for index, word in enumerate(words):
        if word & 0x7C000000 == 0x14000000:
            if called(index, word):
                found[f'call {called(index, word)}'] += 1
        elif word & 0x3B000000 == 0x39000000 and word >> 5 & 31 != 31:
            size = 4 if word >> 26 & 1 and word >> 23 & 1 else word >> 30
            found[f'{"load" if word >> 22 & 3 else "store"}{1 << size} +{(word >> 10 & 0xFFF) << size:#x}'] += 1
        elif word & 0x7F800000 in (0x52800000, 0x72800000) and word >> 5 & 0xFFFF > 8:
            found[f'constant {word >> 5 & 0xFFFF:#x}'] += 1
        elif word & 0x7F00001F == 0x7100001F and word >> 10 & 0xFFF > 1:
            found[f'compare {word >> 10 & 0xFFF:#x}'] += 1
    return found


def compare(library, file, symbol):
    """(how alike, what only Apple's version has, what only ours has)"""
    address, body = library.body(symbol)

    def apple_target(index, word):
        distance = word & 0x3FFFFFF
        target = address + 4 * (index + distance - ((distance >> 25) << 26))
        return library.names_at.get(target, [None])[0]

    section, start, end = file.body(symbol)
    words = list(struct.unpack(f'<{(end - start) // 4}I', file.bytes_between(section, start, end)))
    targets = {}
    for offset, relocation in file.references(symbol):
        targets[offset // 4] = file.symbols[relocation.symbol].name
        if relocation.kind != CALL:
            words[offset // 4] = 0

    theirs = features(struct.unpack(f'<{len(body) // 4}I', body[:len(body) // 4 * 4]), apple_target)
    ours = features(words, lambda index, word: targets.get(index))
    total = sum(theirs.values()) + sum(ours.values()) or 1
    different = sum((theirs - ours).values()) + sum((ours - theirs).values())
    return 1 - different / total, theirs - ours, ours - theirs


def listed(found):
    return ', '.join(f'call {short(name[5:])}' if name.startswith('call ') else name for name in sorted(found.elements()))


if __name__ == '__main__':
    library, work = sys.argv[1:]
    finder = FunctionFinder(library, os.path.abspath(work))
    print(len(finder.objects.edited), 'edited files; edited headers, whose other users are not looked at:', *finder.objects.headers or ['none'])

    finder.find_changed()
    print(len(finder.changed), 'functions change')
    for chip in CHIPS:
        finder.follow(chip)
    for chip in CHIPS:
        finder.write_list(chip)

    for symbol, source in finder.changed.items():
        if not any(finder.is_separate(chip, symbol) for chip in CHIPS):
            print('  not separate in Apple\'s file:', short(symbol), source)
