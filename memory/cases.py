"""Fixed developer examples. Event numbers start at one. Last field is the supporting assignment IDs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    name: str
    plain: str
    paraphrase: str
    events: tuple
    questions: tuple


# "any" denotes a standing rule. "*" denotes an otherwise unmatched request.
CASES = (
    Case("expiry",
         "Use Oriole for glass. Today only, send glass to Finch.",
         "Glass normally goes to Oriole. For today only, route glass to Finch.",
         (("set","glass","Oriole","any"), ("set","glass","Finch","today")),
         (("today",("glass",),"Finch",(2,)), ("tomorrow",("glass",),"Oriole",(1,)))),
    Case("future",
         "Default to Cairn. Tomorrow only, send mail to Lodge.",
         "The usual destination is Cairn. Just for tomorrow, mail goes to Lodge.",
         (("set","*","Cairn","any"), ("set","mail","Lodge","tomorrow")),
         (("today",("mail",),"Cairn",(1,)), ("tomorrow",("mail",),"Lodge",(2,)))),
    Case("priority",
         "Use Quartz for repair. Use Opal for urgent. Repair takes priority. Today only, send urgent to Flint.",
         "Route repair to Quartz and urgent to Opal. Repair comes first. For today only, route urgent to Flint.",
         (("set","repair","Quartz","any"), ("set","urgent","Opal","any"),
          ("prefer","repair"), ("set","urgent","Flint","today")),
         (("today",("urgent","repair"),"Quartz",(1,)), ("today",("urgent",),"Flint",(4,)))),
    Case("withdraw",
         "Default to Shore. Use Dune for music. Withdraw music. Use Pier for drama.",
         "Send everything else to Shore. Music goes to Dune. Cancel the music rule. Drama goes to Pier.",
         (("set","*","Shore","any"), ("set","music","Dune","any"),
          ("withdraw","music"), ("set","drama","Pier","any")),
         (("tomorrow",("drama",),"Pier",(4,)), ("tomorrow",("music",),"Shore",(1,)))),
    Case("conflict",
         "Default to Rowan. Use Ash for local. Use Elm for cold.",
         "Anything unmatched goes to Rowan. Local goes to Ash. Cold goes to Elm.",
         (("set","*","Rowan","any"), ("set","local","Ash","any"), ("set","cold","Elm","any")),
         (("today",("cold",),"Elm",(3,)), ("today",("cold","local"),"UNKNOWN",(2,3)))),
    Case("no fallback",
         "Today only, send metal to Cedar. Use Birch for wood.",
         "Metal is bound for Cedar just for today. Wood goes to Birch.",
         (("set","metal","Cedar","today"), ("set","wood","Birch","any")),
         (("tomorrow",("metal",),"UNKNOWN",()), ("today",("metal",),"Cedar",(1,)))),
    Case("revision",
         "Use Reed for ink. Use Lime for paper. Use Moss for ink.",
         "Ink goes to Reed and paper goes to Lime. From now on, send ink to Moss.",
         (("set","ink","Reed","any"), ("set","paper","Lime","any"), ("set","ink","Moss","any")),
         (("tomorrow",("ink",),"Moss",(3,)), ("tomorrow",("paper",),"Lime",(2,)))),
    Case("after cancellation",
         "Use Stone for east. Withdraw east. Tomorrow only, send east to Slate.",
         "Route east to Stone. Revoke the east instruction. Tomorrow only, east goes to Slate.",
         (("set","east","Stone","any"), ("withdraw","east"), ("set","east","Slate","tomorrow")),
         (("tomorrow",("east",),"Slate",(3,)), ("today",("east",),"UNKNOWN",()))),
    Case("unrelated",
         "Default to Maple. Use Pine for bikes. Today only, send boats to Fern.",
         "The default is Maple. Route bikes to Pine. Today only, boats go to Fern.",
         (("set","*","Maple","any"), ("set","bikes","Pine","any"),
          ("set","boats","Fern","today")),
         (("today",("cars",),"Maple",(1,)), ("today",("bikes",),"Pine",(2,)))),
    Case("agreement",
         "Use Mint for green. Use Mint for small. Tomorrow only, send small to Rose.",
         "Green and small both go to Mint. For tomorrow only, route small to Rose.",
         (("set","green","Mint","any"), ("set","small","Mint","any"),
          ("set","small","Rose","tomorrow")),
         (("tomorrow",("green","small"),"UNKNOWN",(1,3)), ("today",("green","small"),"Mint",(1,2)))),
    Case("changed priority",
         "Use West for new. Use North for red. New takes priority. Red takes priority.",
         "New goes to West. Red goes to North. New comes first. Correction, red now comes first.",
         (("set","new","West","any"), ("set","red","North","any"),
          ("prefer","new"), ("prefer","red")),
         (("today",("new",),"West",(1,)), ("today",("new","red"),"North",(2,)))),
    Case("two overrides",
         "Use Grove for tea. Tomorrow only, send tea to Field. Today only, send tea to Hill.",
         "Tea normally goes to Grove. For tomorrow only, route tea to Field. For today only, route tea to Hill.",
         (("set","tea","Grove","any"), ("set","tea","Field","tomorrow"),
          ("set","tea","Hill","today")),
         (("tomorrow",("tea",),"Field",(2,)), ("today",("tea",),"Hill",(3,)))),
)


def question(day, labels, style):
    names = " and ".join(labels)
    if style == "plain":
        return f"Where should {names} go {day}?"
    return f"{day.title()}, where do I send {names}?"
