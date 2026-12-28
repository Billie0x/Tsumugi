"""usage: direct_fixes.py LIBRARY IN OUT   makes the fixes that change Apple's file itself; a library without any is copied"""
import sys
import audio_buffer, occlusion_query, stream_scripts

FIXES = {'WebCore': (stream_scripts, audio_buffer), 'ANGLE': (occlusion_query,)}

if __name__ == '__main__':
    library, source, destination = sys.argv[1:]
    data = bytearray(open(source, 'rb').read())
    for fix in FIXES.get(library, ()):
        fix.fix(data)

    with open(destination, 'wb') as out:
        out.write(data)
