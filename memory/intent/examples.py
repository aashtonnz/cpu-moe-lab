"""Generate labeled, normalized speech acts with no test examples as input."""
import random

TITLES=['atlas','the atlas meeting','my atlas appointment','the meeting called atlas',
        'the atlas call','our atlas gathering','our atlas meeting','the atlas session']
SLOTS=['tomorrow at 10:30','10:30 tomorrow','tomorrow 10:30']
CANCEL='cancel|drop|scrap|remove|delete|withdraw|call off|abandon|axe|eliminate|strike out|erase|unschedule|pull the plug on'.split('|')
RETAIN='keep|retain|preserve|maintain|save|confirm|leave in place|hold on to|stick with|go ahead with|proceed with'.split('|')
MOVE='move|shift|reschedule|rebook|relocate|switch|transfer|change|postpone|push|bring forward|advance|reset'.split('|')
CANCELLED='cancelled|canceled|scrapped|dropped|removed|deleted|withdrawn|called off|abandoned|axed|erased|unscheduled'.split('|')
KEPT='kept|retained|preserved|maintained|confirmed|left unchanged|left intact|saved|kept in place'.split('|')
MOVED='moved|shifted|rescheduled|rebooked|switched|transferred|changed|postponed|pushed|advanced|reset'.split('|')

FORMS={
 'cancel':(['C N','C N','C N from the calendar','take N off the schedule','call N off',
            'remove N from my diary','strike N from the calendar','cancel the booking for N'],
           ['N was X','N is X','N has been X','we X N','i have X N','i X N',
            'N is off','N is no longer on the calendar','the cancellation of N is confirmed',
            'we have X N','i took N off the calendar','it is confirmed that N has been X',
            'N will no longer take place','i called N off','i have gone ahead and X N']),
 'keep':(['K N','K N','keep N as scheduled','leave N alone','leave N as it is','leave N on my calendar',
          'keep N on the schedule','let N stand','keep N unchanged','keep N in place','do not C N',
          "don't C N",'avoid cancelling N','make sure N stays on','skip cancelling N'],
         ['N has been Y','N was Y','we Y N','i have Y N','N is still on','N stays on the calendar',
          'N remains on the schedule','N is going ahead','N will go ahead as planned',
          'we decided to keep N','N has not been X','N was not X','i did not C N',
          'N remains as scheduled','N is unchanged','N will proceed','N is going ahead as scheduled',
          'i decided against cancelling N','we kept N in place']),
 'move':(['M N to T','M N to T','M N for T','change the time of N to T',
          'put N at T instead','make T the new time for N','give N a new start of T','set N for T'],
         ['N has been Z to T','N was Z to T','N is Z to T','we Z N to T','i have Z N to T',
          'i Z N to T','the new time for N is T','N now starts at T','N is now at T',
          'the move of N to T is confirmed','N is set for T','N now takes place at T',
          'N has a new time of T','we have Z N to T','i already Z N to T']),
 'decline':(['do not M N to T',"don't M N to T",'keep N where it is instead of T',
             'leave N unchanged rather than moving it to T','keep N at its old time not T',
             'avoid moving N to T','decline the move of N to T','reject the proposal to M N to T',
             'reject T for N','keep the original time for N instead of T','rule out T for N',
             'leave N as scheduled and skip the move to T','say no to moving N to T'],
            ['N was not Z to T','N has not been Z to T','i did not M N to T',
             'we decided against moving N to T','we rejected the move of N to T',
             'the move of N to T was rejected','T was ruled out for N','we declined T for N',
             'N remains at its original time not T','we kept N as scheduled instead of T',
             'the proposed change of N to T has been declined','we decided not to M N to T',
             'i turned down the move of N to T','we kept N unchanged rather than moving it to T'])
}
ASK=['','please','kindly','could you','can you please','please go ahead and','i want you to',
     'i need you to','would you','would you please','go ahead and','make sure you','will you',
     'i am asking you to','i request that you','please','']
PERHAPS=['we might','i may','perhaps we could','maybe we should','i am hoping to','i hope to',
         'i am considering whether to','i am thinking i might','we could possibly','we are tempted to',
         'we may yet','there is a chance we will','we might want to','it is possible we will',
         'we are debating whether to','i would like to','i am wondering whether to','i might decide to',
         'there is a possibility we will','we have yet to decide whether to','i am inclined to']
IDEAS={
 'cancel':['we are considering cancelling N','N might be X','N could be X','i am thinking about scrapping N',
           'the cancellation of N is only an idea','N may be X','perhaps N will be X'],
 'keep':['N might stay on','we are considering keeping N','i am thinking about retaining N','we may decide not to C N',
         'N could still go ahead','N might not be X','perhaps N will stay on the schedule'],
 'move':['we are considering moving N to T','i am thinking of shifting N to T','N might be Z to T',
         'N may be Z to T','T is a possible new time for N','i am hoping N can be Z to T',
         'the proposed move for N to T is tentative','we are floating the idea of moving N to T'],
 'decline':['we might not M N to T','i am considering rejecting T for N','we might decide against moving N to T',
            'we are thinking about keeping N as scheduled instead of T','we may not M N to T',
            'i am leaning against moving N to T','we could decline the move of N to T']
}
OTHER=['did you C N','is N X','has N been Y','who X N','when was N X','what if we C N',
       'should i K N','is N still on','tell me if N was X','do i need to C N','could N be X',
       'if approved C N','C N subject to permission','C N if the room is needed',
       'i was asked to C N','someone said to K N','what does C N mean','ask someone to C N',
       'has N been Z to T','did we M N to T','is T available for N','should i M N to T',
       'when did we M N to T','who Z N to T','was N Z to T','M N to T if approved',
       'they asked whether we could M N to T','tell me whether N was Z to T','do we need to M N to T',
       'can we M N to T','is there a request to M N to T','if needed M N to T']


def training(seed=571):
    r=random.Random(seed)
    pick=r.choice
    def render(pattern):
        table={k:pick(v) for k,v in [('N',TITLES),('T',SLOTS),('C',CANCEL),('K',RETAIN),
                                        ('M',MOVE),('X',CANCELLED),('Y',KEPT),('Z',MOVED)]}
        return ' '.join(table.get(w,w) for w in pattern.split())
    data={}
    for op,(verb,fact) in FORMS.items():
        for intent in ('fact','request','possible'):
            sentences=set()
            while len(sentences)<400:
                if intent=='fact':
                    template=pick(['','','','just to confirm','as of now','for the record','good news','update'])+' '+pick(fact)
                elif intent=='request':
                    template=pick(ASK)+' '+pick(verb)+pick(['','','',' please',' for me',' thanks'])
                elif r.random()<.35:
                    template=pick(IDEAS[op])
                else:
                    template=pick(PERHAPS)+' '+pick(verb)
                sentences.add(render(template))
            for s in sorted(sentences):
                data[s]=(intent,'keep' if op=='decline' else op)
    negative=set()
    while len(negative)<800:
        negative.add(render(pick(['','','please','just checking','please tell me'])+' '+pick(OTHER)))
    if negative & set(data):
        raise ValueError('Conflicting labels')
    for text in sorted(negative):
        data[text]=('clarify','clarify')
    pairs=sorted(data.items())
    r.shuffle(pairs)
    return pairs
