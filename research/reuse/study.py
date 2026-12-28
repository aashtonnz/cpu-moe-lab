"""T-90. Each message is a self-contained snapshot, with no visible chat history."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
from prompts import render

HERE=Path(__file__).resolve().parent
EXE=Path('build-stage2/out/session')
MODEL='Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
WEIGHTS='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
MODES=('whole','split','reuse')
STEPS=('first','follow','change','withdraw','unrelated')
INTRO='Use only the information given. If the answer is missing, say UNKNOWN. Use the shortest exact words or a number without units. Give only the answer.'
# Document stem, two snapshots of a changing field, withdrawal, two questions and separate control.
CASES=[
 ('Workshop',
  'The community centre is running a repair workshop on Saturday. Volunteers will meet by the main entrance. The sewing machines are stored in Maple and tools should be returned to the caretaker after the session.',
  'The workshop room is {}.', 'The workshop room has not been decided.',
  'Which day is the workshop?', 'Saturday', 'Which room will host the workshop?', 'Pine', 'Birch',
  'A delivery arrived at the side entrance in a red van. What colour was the van?', 'red'),
 ('Freight',
  'Load 36 is a refrigerated shipment from Nelson. The manifest was filed by Hana. The packing team checked the seals before departure. The driver must keep the engine running during the unloading inspection.',
  'The destination is {}.', 'The destination field is blank.',
  'Who filed the manifest?', 'Hana', 'What is the destination?', 'Dunedin', 'Timaru',
  'New staff collect their passes in the lobby. Where do they collect passes?', 'lobby'),
 ('Grant',
  'The science grant closes in October. Students can submit project plans in either language. Each application must identify a supervisor. A volunteer panel will check the forms and publish a shortlist.',
  'The individual award is {} dollars.', 'Funding per person is awaiting approval.',
  'When do applications close?', 'October', 'How many dollars does each winner receive?', '850', '640',
  'The spring catalogue lists 32 items and has a green cover. How many items are listed?', '32'),
 ('Clinic',
  'A mobile clinic will visit the valley on Monday. Visitors should bring their last appointment card. The morning session is for children. A shaded waiting area will be available next to the hall.',
  'The nurse leading the clinic is {}.', 'A lead nurse has yet to be assigned.',
  'On what day will the clinic visit?', 'Monday', 'Who is the lead nurse?', 'Ana', 'Moana',
  'The gallery bought a painting by Theo in May. Who painted it?', 'Theo'),
 ('Printing',
  'The library newsletter goes to print in June. The editor wants a short review of the winter reading programme. The first page lists the branch addresses and opening hours. Send photographs separately.',
  'Print {} copies.', 'The print quantity is still under discussion.',
  'In which month does printing begin?', 'June', 'How many copies should be printed?', '420', '275',
  'The park pool opened in 1982 and closed in 2021. In which year did it open?', '1982'),
 ('Roster',
  'Festival staff enter through the east gate. Parking is free for performers. The organisers will hold a safety briefing near the sound desk before rehearsals. Report any lost property to the front office.',
  'The stage manager is {}.', 'The stage manager position is vacant.',
  'Which gate do staff use?', 'east', 'Who is the stage manager?', 'Noor', 'Iris',
  'The orchard sends apples to Otaki every week. Where are the apples sent?', 'Otaki')]


def sessions():
    for name,stem,field,missing,q1,a1,q2,a2,a3,other,last in CASES:
        rows=[]
        for step,s,q,a,stale in [
            ('first',field.format(a2),q1,a1,[]),('follow',field.format(a2),q2,a2,[]),
            ('change',field.format(a3),q2,a3,[a2]),('withdraw',missing,q2,'UNKNOWN',[a2,a3]),
            ('unrelated','',other,last,[])]:
            text=(stem+' '+s+'\n\n' if s else '')+q
            rows.append(dict(name=name,step=step,text=text,answer=a,stale=stale))
        yield rows


def jobs():
    yield 'warm','whole',1,render(['Reply READY.'],'large'),None
    for i,(rows,order) in enumerate(zip(sessions(),itertools.permutations(MODES),strict=True)):
        for mode in order:
            for j,r in enumerate(rows):
                label=hashlib.sha256(f'90-{i}-{j}-{mode}'.encode()).hexdigest()[:16]
                yield label,mode,int(j==0),render([INTRO+'\n\n'+r['text']],'large'),r


def stream():
    return b''.join(f'{key} {mode} {reset} {len(s.encode())}\n'.encode()+s.encode()
                    for key,mode,reset,s,_ in jobs())


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def run(models,out):
    assert sha(models/MODEL)==WEIGHTS
    out.mkdir(parents=True,exist_ok=False)
    req=out/'requests.in'
    req.write_bytes(stream())
    meta=dict(base='ecb67717216614e37a055161eeb18ed3d4d324b3',model=MODEL,weights=WEIGHTS,
              revision='a06e946bb6b655725eafa393f4a9745d460374c9',binary=sha(EXE),inputs=sha(req),
              lock=sha(HERE/'lock.sha256'),threads=4,accelerator=None,cap=24,block=32)
    (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (out/'runtime.log').open('xb') as log:
        subprocess.run([EXE,models/MODEL,req,out/'trace.tsv'],check=True,stderr=log,
                       env=dict(os.environ,OMP_NUM_THREADS='4'))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
