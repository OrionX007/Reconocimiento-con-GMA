from typing import NamedTuple


class Theme(NamedTuple):
    name: str
    dark: bool
    base: str
    panel: str
    field: str
    hover: str
    border: str
    accent: str
    selection: str
    text: str
    muted: str


THEMES = {
    "dark": Theme("Oscuro", True, "#202020", "#292929", "#333333", "#454545",
                  "#666666", "#479EF5", "#0E4775", "#FAFAFA", "#D6D6D6"),
    "light": Theme("Claro", False, "#F5F5F5", "#FFFFFF", "#FFFFFF", "#EBF3FC",
                   "#C7C7C7", "#0F6CBD", "#0F6CBD", "#242424", "#424242"),
    "christmas": Theme("Navidad", True, "#092B25", "#103C34", "#174B41", "#236052",
                       "#568A77", "#FFD485", "#A32640", "#FFF9ED", "#D6E9DC"),
    "ocean": Theme("Océano", True, "#071C32", "#0D2945", "#143857", "#205173",
                   "#396484", "#54DBE4", "#086372", "#F1FAFF", "#B9DDEC"),
    "lavender": Theme("Lavanda", False, "#F1EEF9", "#FBFAFF", "#FFFFFF", "#EAE2FC",
                      "#C8BADD", "#683CAF", "#6638A0", "#27183D", "#514167"),
    "coffee": Theme("Café", False, "#F5EDE1", "#FFF9F0", "#FFFDFA", "#F5E1C9",
                    "#CBB59C", "#904321", "#894125", "#38251A", "#624C39"),
}
