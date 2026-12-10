"""Build a clean copy of Dance for the students, without Embody, Envoy or Claude files.

Usage (from the repo root, TouchDesigner may stay open):
    python tools/build_student_package.py [--out DIR] [--zip]

It reads the committed TouchDesigner/DanceWorkshop.toe (save in TD first) and
never changes it. Steps:
  1. Copy the .toe to a temp folder and expand it with TD's toeexpand.
  2. Remove the Embody COMP, the externalizations table and the annotation
     around them.
  3. Unlink the DATs from their project1/... files (their text is stored in
     the .toe too) and remove Embody's tags.
  4. Collapse it again with toecollapse and check the result.
  5. Add the files the project opens: toxes/MediaPipe.tox and media/.

Output (default dist/DanceWorkshop-Student):
    DanceWorkshop-Student/
        README.txt
        TouchDesigner/DanceWorkshop.toe
        TouchDesigner/toxes/MediaPipe.tox
        media/...
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TD_BIN = r'C:\Program Files\Derivative\TouchDesigner\bin'
SOURCE_TOE = os.path.join(REPO, 'TouchDesigner', 'DanceWorkshop.toe')
DEFAULT_NAME = 'DanceWorkshop'

# Embody's tags. Other tags (TDExtension and so on) stay.
EMBODY_TAGS = {'tdxn', 'tdn', 'py', 'glsl', 'tsv', 'json', 'xml', 'txt', 'tox', 'embody_internal'}

README = """Interactive Dance - Dance inputs (TouchDesigner)
=================================================

Open TouchDesigner/{name}.toe with TouchDesigner 2025.
The status window opens full screen. Escape closes it.

Dance reads the wearables, the webcam (body tracking) and the music, and
sends the signals by OSC to the Projection Mapping Rig (127.0.0.1:9000)
and the webcam picture by Spout ("camera").

Keep the folders as they are: the project loads
TouchDesigner/toxes/MediaPipe.tox and the files in media/.

---

Abra TouchDesigner/{name}.toe con TouchDesigner 2025.
La ventana de estado se abre en pantalla completa. Escape la cierra.

Dance lee los sensores, la camara web (seguimiento del cuerpo) y la musica,
y envia las senales por OSC al Projection Mapping Rig (127.0.0.1:9000)
y la imagen de la camara por Spout ("camera").

No cambie las carpetas: el proyecto carga TouchDesigner/toxes/MediaPipe.tox
y los archivos de media/.
"""


def run(tool, *args, cwd, makes):
    """Run toeexpand or toecollapse. Their exit code is not 0 even on success,
    so success is the file or folder they make."""
    exe = os.path.join(TD_BIN, tool)
    result = subprocess.run([exe, *args], cwd=cwd, capture_output=True, text=True)
    if not os.path.exists(os.path.join(cwd, makes)):
        sys.exit('%s failed:\n%s%s' % (tool, result.stdout, result.stderr))


def read(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8', 'surrogateescape')


def write(path, text):
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8', 'surrogateescape'))


def embodyAnnotations(project):
    """Names of the annotations in project1 whose title names Embody."""
    names = []
    for entry in os.listdir(project):
        if entry.endswith('.parm') and re.search(r'^Titletext .*Embody', read(os.path.join(project, entry)), re.M):
            names.append(entry[:-len('.parm')])
    return names


def strip(expanded):
    """Remove Embody from an expanded .toe folder. Returns the removed toc entries."""
    project = os.path.join(expanded, 'project1')
    removedNames = ['Embody', 'externalizations'] + embodyAnnotations(project)
    removedPrefixes = tuple('project1/%s' % n for n in removedNames)
    for name in removedNames:
        folder = os.path.join(project, name)
        if os.path.isdir(folder):
            shutil.rmtree(folder)
        for entry in os.listdir(project):
            if entry.rsplit('.', 1)[0] == name:
                os.remove(os.path.join(project, entry))

    toc = expanded[:-len('.dir')] + '.toc'
    lines = read(toc).split('\n')
    kept = [line for line in lines
            if not any(line == p or line.startswith(p + '.') or line.startswith(p + '/') for p in removedPrefixes)]
    write(toc, '\n'.join(kept))

    for root, _dirs, files in os.walk(expanded):
        for entry in files:
            path = os.path.join(root, entry)
            if entry.endswith('.parm'):
                text = read(path)
                if re.search(r'^file \d+ "?project1/', text, re.M):
                    # The DAT's text is stored in the .toe: drop the link to the repo file.
                    text = re.sub(r'^file \d+ "?project1/[^\n]*\n', '', text, flags=re.M)
                    text = re.sub(r'^syncfile \d+ [^\n]*\n', '', text, flags=re.M)
                    write(path, text)
            elif entry.endswith('.n'):
                text = read(path)
                match = re.search(r'^tags (\d+) (\d+) ([^\n]*)$', text, re.M)
                if match:
                    tags = match.group(3).split(' ')
                    keep = [t for t in tags if t not in EMBODY_TAGS and not t.startswith('tdxn_exclude')]
                    if keep != tags:
                        line = 'tags %s %d %s' % (match.group(1), len(keep), ' '.join(keep)) if keep else ''
                        text = text[:match.start()] + line + text[match.end() + (0 if keep else 1):]
                        write(path, text)
    return len(lines) - len(kept)


def check(expanded):
    """Fail if anything of Embody or a link to the repo files is left."""
    problems = []
    for root, _dirs, files in os.walk(expanded):
        for entry in files:
            path = os.path.join(root, entry)
            rel = os.path.relpath(path, expanded).replace('\\', '/')
            if rel.startswith('project1/Embody') or rel.startswith('project1/externalizations'):
                problems.append(rel)
            elif entry.endswith('.parm') and re.search(r'^file \d+ "?project1/', read(path), re.M):
                problems.append(rel + ': file link')
            elif entry.endswith('.n') and re.search(r'^tags .*\btdxn\b', read(path), re.M):
                problems.append(rel + ': tdxn tag')
    if problems:
        sys.exit('Embody is still in the package:\n  ' + '\n  '.join(problems[:20]))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out', default=os.path.join(REPO, 'dist', 'DanceWorkshop-Student'),
                        help='package folder; with --name, the folder that gets a <name> folder')
    parser.add_argument('--name', help='name of the package folder and of the .toe (default DanceWorkshop.toe)')
    parser.add_argument('--zip', action='store_true', help='also make a zip of the package beside it')
    args = parser.parse_args()
    out = os.path.abspath(os.path.join(args.out, args.name) if args.name else args.out)
    TOE_NAME = (args.name or DEFAULT_NAME) + '.toe'

    with tempfile.TemporaryDirectory() as work:
        shutil.copy2(SOURCE_TOE, os.path.join(work, TOE_NAME))
        run('toeexpand.exe', TOE_NAME, cwd=work, makes=TOE_NAME + '.dir')
        expanded = os.path.join(work, TOE_NAME + '.dir')
        removed = strip(expanded)
        check(expanded)
        os.remove(os.path.join(work, TOE_NAME))
        run('toecollapse.exe', TOE_NAME + '.dir', cwd=work, makes=TOE_NAME)
        built = os.path.join(work, TOE_NAME)

        # Check the collapsed file once more, from scratch.
        verify = os.path.join(work, 'verify')
        os.makedirs(verify)
        shutil.copy2(built, os.path.join(verify, TOE_NAME))
        run('toeexpand.exe', TOE_NAME, cwd=verify, makes=TOE_NAME + '.dir')
        check(os.path.join(verify, TOE_NAME + '.dir'))

        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(os.path.join(out, 'TouchDesigner', 'toxes'))
        shutil.copy2(built, os.path.join(out, 'TouchDesigner', TOE_NAME))

    shutil.copy2(os.path.join(REPO, 'TouchDesigner', 'toxes', 'MediaPipe.tox'),
                 os.path.join(out, 'TouchDesigner', 'toxes', 'MediaPipe.tox'))
    shutil.copytree(os.path.join(REPO, 'media'), os.path.join(out, 'media'))
    with open(os.path.join(out, 'README.txt'), 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(README.format(name=TOE_NAME[:-len('.toe')]))
    print('Removed %d entries from the .toe. Package: %s' % (removed, out))
    if args.zip:
        archive = shutil.make_archive(out, 'zip', os.path.dirname(out), os.path.basename(out))
        print('Zip: %s' % archive)


if __name__ == '__main__':
    main()
