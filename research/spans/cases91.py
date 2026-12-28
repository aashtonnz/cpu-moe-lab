"""Fictional development requests. Only question and shuffled notes reach the writer."""
import random

# Each variant changes one fact. Four notes mix useful material with distractors.
CASES=[
('Ferry','relay',
 'Send passengers a two-sentence notice with the current departure instructions and what to bring. Leave out earlier arrangements.',
 ['Passengers must now board at the {0} landing beside the coastguard station and arrive at least fifteen minutes before sailing.',
  'Please bring the original booking confirmation and photo identification for everyone travelling on the reservation.',
  'The original itinerary directed passengers to the Harbour landing before the maintenance work was announced.',
  'The crew will meet in the upstairs office after the morning crossing.'],
 ('North','South'),'Current landing by coastguard, at least 15 minutes early, original booking confirmation and photo ID for everyone. No Harbour or crew.'),
('Library','relay',
 'Write two sentences for visitors on where to return books during renovations and when returns are processed. Exclude staff details.',
 ['During renovations, please leave borrowed books in the secure chute beside the {0} entrance to the town hall.',
  'Library staff empty the chute each weekday morning, and returned items appear on your account by the end of that day.',
  'The branch manager will attend the budget review on Thursday afternoon.',
  'The returns desk inside the library closed when the building work started.'],
 ('east','west'),'Correct town hall entrance and chute, weekday morning emptying, same-day account update. No staff meeting.'),
('Race','relay',
 'Give runners two sentences covering the revised collection point and the rule for collecting a packet for someone else.',
 ['Race packets are now available from the information tent beside the {0} field rather than from the stadium ticket office.',
  'If you are collecting a packet for another runner, bring their signed permission and a copy of their registration email.',
  'Last year the organisers charged a small fee for posting race packets.',
  'The start line is close to the footbridge over the river.'],
 ('cricket','rugby'),'Current information tent and field, signed permission and registration email copy. No claim of current fee.'),
('Gallery','relay',
 'Give exhibitors a two-sentence delivery reminder. Include the current receiving hours and packing requirements only.',
 ['The gallery accepts deliveries at the service door each Tuesday between {0} and noon, when a technician is available.',
  'Wrap each framed work separately in protective material and attach a label showing the artist’s name and the title.',
  'The original invitation listed Monday as the delivery day, but the building is closed on Mondays.',
  'The opening reception is scheduled for the first weekend in June.'],
 ('8 am','10 am'),'Tuesday from correct time to noon, service door, separate protective wrapping, label with artist and title. No old schedule or reception.'),

('Shuttle','combine',
 'Brief the organiser in three sentences. State the group size and shuttle capacity, then calculate the minimum number of trips and explain why.',
 ['There are {0} guests waiting at the station, and everyone needs a ride to the conference centre.',
  'The only available shuttle can carry up to twelve guests per trip in addition to its driver.',
  'The original invitation went out to sixty people in the district.',
  'The driver will collect a parcel after the last trip.'],
 ('36','37'),'Current count, 12 guests per trip, minimum 3 for 36 or 4 for 37, explain exact fit or overflow.'),
('Bakery','combine',
 'Write a short update for the baker. State the flour on hand and the requirement per batch, then explain how many complete batches are possible and how much flour remains.',
 ['The storeroom contains {0} kilograms of bread flour available for today’s production run.',
  'Each batch of the standard loaf requires four kilograms of bread flour before the other ingredients are added.',
  'The supplier will deliver a separate order next month.',
  'The price of flour was discussed at the last staff meeting.'],
 ('19','21'),'Current stock, 4 kg per batch, 4 batches and 3 kg for 19 or 5 and 1 for 21. Explain calculation.'),
('Museum','combine',
 'Tell the teacher when the group arrives and when admission closes. Work out whether they can enter and by how many minutes.',
 ['The school group is expected to reach the museum entrance at {0} on the day of the visit.',
  'The museum admits its final visitors at 15:30 even though the exhibition rooms remain open for another hour.',
  'The souvenir shop closes at 17:00 on weekdays.',
  'The school previously considered visiting in the morning.'],
 ('15:22','15:38'),'Correct arrival and 15:30 cutoff, yes by 8 minutes or no by 8 minutes. Do not use closing time instead of admission.'),
('Garden','combine',
 'Give the treasurer a short paragraph with the approved budget and the two costs. Explain whether the order fits and state the amount left over or missing.',
 ['The committee approved a total budget of {0} dollars for the new community garden this season.',
  'The nursery has quoted 180 dollars for the plants and another 45 dollars for delivery to the site.',
  'An earlier proposal included a separate grant that was ultimately withdrawn.',
  'The garden club meets on the first Wednesday of each month.'],
 ('240','210'),'Budget, 180 plus 45, total 225 or equivalent calculation, 15 spare for 240 or short for 210.'),

('Payment','explain',
 'Explain in your own words whether we can mark the invoice paid. Give the reason and one sensible next step in two sentences. Do not quote the notes.',
 ['The customer promised to pay the outstanding invoice before Friday.',
  'The bank record {0}.',
  'The payment policy requires a matching deposit before the invoice can be closed.',
  'A tracking number was issued when the order shipped.'],
 ('shows a deposit matching this invoice','shows no deposit matching this invoice'),'Apply matching deposit rule. Yes and record or close if present. No and check or seek proof if absent. Give a concrete next step.'),
('Bus','explain',
 'In two sentences of your own, advise a commuter which pass to buy and why. Compare what both choices cost this week. Do not quote the notes.',
 ['An unlimited weekly bus pass costs 24 dollars.',
  'Each single bus journey costs 3 dollars.',
  'The commuter plans to take {0} journeys this week.',
  'The station has a new timetable display.'],
 ('6','10'),'Choose singles at 18 vs 24 for six or weekly at 24 vs 30 for ten, explaining the cost comparison.'),
('Seeds','explain',
 'Write two original sentences explaining whether we can conclude that the fertiliser caused faster growth and why. Mention the key experimental control. Do not quote the notes.',
 ['The fertilised seedlings grew faster than the seedlings without fertiliser.',
  'The two groups were assigned randomly and received equal water and identical soil.',
  'The fertilised seedlings received {0} sunlight compared with the other group.',
  'The pots were numbered in pencil.'],
 ('the same amount of','twice as much'),'Same light supports a causal interpretation with random assignment and controlled factors, without claiming proof. Double light confounds attribution. Identify light explicitly.'),
('Backup','explain',
 'Advise the team in two original sentences whether the old server can be retired. Explain the decisive evidence and give a next action. Do not quote the notes.',
 ['The migration policy permits retirement only after a successful restore test.',
  'The files were copied to the new server on Sunday.',
  'The restore test {0}.',
  'A replacement monitor is on order.'],
 ('successfully recovered every file','has not been run'),'Apply restore rule. Yes after successful recovery with an appropriate follow-up, otherwise no and run a restore test. Copy alone is not enough.')
]


def cases():
    rows=[]
    for i,(name,kind,question,notes,values,rubric) in enumerate(CASES):
        order=list(range(4))
        random.Random(910+i).shuffle(order)
        for v in values:
            rows.append(dict(name=name,kind=kind,question=question,value=v,rubric=rubric,
                             notes=[notes[j].format(v) for j in order]))
    assert len(rows)==24 and len({tuple(x['notes']) for x in rows})==24
    return rows
