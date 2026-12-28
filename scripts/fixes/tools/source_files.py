"""usage: source_files.py LIBRARY WORK   lists the public source files Apple builds LIBRARY from, as original/LIBRARY/PATH

The bundles in Sources.txt come first, then what the Xcode project adds. Files that are only in Apple's own build are left out."""
import os, re, sys

COMPILED = re.compile(r'\.(cpp|cc|mm)$')


def bundled(folder):
    for part in '', 'Platform/':
        for name in 'Sources.txt', 'SourcesCocoa.txt':
            path = f'{folder}/{part}{name}'
            if not os.path.exists(path):
                continue
            for line in open(path):
                words = line.split('//')[0].split()
                if words and COMPILED.search(words[0]):
                    yield words[0]


def in_project(folder, library):
    """what the Xcode project compiles; it gives the names without their folders, and it only mentions the files for libwebrtc"""
    project = open(f'{folder}/{library}.xcodeproj/project.pbxproj').read()
    compiled = set(re.findall(r'/\* (\S+) in Sources \*/', project))
    mentioned = set(re.findall(r'/\* (\S+) \*/ = {isa = PBXFileReference', project))

    for place, folders, files in os.walk(folder):
        folders[:] = sorted(set(folders) - {'testing'})
        names = mentioned if os.path.basename(place) == 'libwebrtc' else compiled
        for name in sorted(files):
            if name in names and COMPILED.search(name):
                yield os.path.relpath(os.path.join(place, name), folder)


def source_files(library, work):
    folder = f'{work}/original/Source/' + ('ThirdParty/ANGLE' if library == 'ANGLE' else library)
    generated = {'WebCore': f'{work}/products/Release-iphoneos/DerivedSources/WebCore', 'WebKit': f'{work}/generated/original'}.get(library)
    paths = [*bundled(folder), *in_project(folder, library)]
    if library == 'WebKit':
        paths += sorted(name for name in os.listdir(generated) if name.endswith('.cpp'))

    found = {}
    for path in paths:
        if os.path.exists(f'{folder}/{path}'):
            found[path] = None
        elif generated and os.path.exists(f'{generated}/{os.path.basename(path)}'):
            found[f'generated/{os.path.basename(path)}'] = None
    return [f'original/{library}/{path}' for path in found]


if __name__ == '__main__':
    print('\n'.join(source_files(*sys.argv[1:])))
