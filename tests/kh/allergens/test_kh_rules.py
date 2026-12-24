"""KH: the allergen rules (D44): 20 self-written ingredient texts and the allergens each must give, including the
German compounds that must not trigger (Buchweizenmehl, Kokosmilch, Muskatnuss) and the hidden ones that must."""

from uuid import uuid4

import pytest

from mealie.kh.allergens.rules import ALLERGENS, allergens_of_line, lines_allergens
from mealie.schema.recipe.recipe import RecipeDraft
from mealie.schema.recipe.recipe_ingredient import IngredientFoodCreate, RecipeIngredient


def test_the_fourteen_keys_in_spec_order():
    assert ALLERGENS == (
        "gluten",
        "crustaceans",
        "eggs",
        "fish",
        "peanuts",
        "soy",
        "milk",
        "nuts",
        "celery",
        "mustard",
        "sesame",
        "sulphites",
        "lupin",
        "molluscs",
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Weizenmehl", {"gluten"}),
        ("Dinkelvollkornmehl", {"gluten"}),
        ("Buchweizenmehl", set()),
        ("Kokosmilch", set()),
        ("Vollmilch", {"milk"}),
        ("Parmesan", {"milk"}),
        ("Worcestersauce", {"fish"}),
        ("Gemüsebrühe", {"celery"}),
        ("Sojasauce", {"soy", "gluten"}),
        ("Mayonnaise", {"eggs", "mustard"}),
        ("Marzipan", {"nuts"}),
        ("Muskatnuss", set()),
        ("Erdnussöl", {"peanuts"}),
        ("Sesamöl", {"sesame"}),
        ("Garnelen", {"crustaceans"}),
        ("Miesmuscheln", {"molluscs"}),
        ("Senf", {"mustard"}),
        ("Weißwein", {"sulphites"}),
        ("Lupinenmehl", {"lupin"}),
        ("Pesto", {"nuts", "milk"}),
        # more compounds the rules must get right
        ("2 EL Mehl", {"gluten"}),
        ("Reis", set()),
        ("Eier", {"eggs"}),
        ("Weintrauben", set()),
        ("Erdnussbutter", {"peanuts"}),
        ("Haferdrink", {"gluten"}),
        # gaps and false alarms found in the audit (v1.1)
        ("Cheddar", {"milk"}),
        ("Halloumi", {"milk"}),
        ("Rührei", {"eggs"}),
        ("Hühnerei", {"eggs"}),
        ("Spiegelei", {"eggs"}),
        ("Eiweiss", {"eggs"}),
        ("Pizzateig", {"gluten"}),
        ("Semmelknödel", {"gluten"}),
        ("Langusten", {"crustaceans"}),
        ("Langustinen", {"crustaceans"}),
        ("Tamarinde", set()),
        ("Tamari", {"soy"}),
        ("Insekten", set()),
        ("Milcheiweiß", {"milk"}),
        ("Weinbergpfirsich", set()),
        ("Brei", set()),
    ],
)
def test_allergens_of_line(text: str, expected: set[str]):
    assert allergens_of_line(text) == expected


def test_case_and_decomposed_umlauts_do_not_matter():
    assert allergens_of_line("GEMÜSEBRÜHE") == {"celery"}
    assert allergens_of_line("Gemüsebrühe") == {"celery"}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # an exception is one compound, not the whole text
        ("Milchreis", {"milk"}),
        ("Kartoffelbrot", {"gluten"}),
        ("Kartoffelnudeln", {"gluten"}),
        ("Maisbrot", {"gluten"}),
        ("Kakaomilch", {"milk"}),
        ("Kokosmilch", set()),
        ("Reismilch", set()),
        ("Hafermilch", {"gluten"}),
        ("Mandelmilch", {"nuts"}),
        ("Buchweizenmehl", set()),
        ("Reismehl", set()),
        ("Maismehl", set()),
        ("Kartoffelmehl", set()),
        ("Kakaobutter", set()),
        ("Erdnussbutter", {"peanuts"}),
        ("Kokosjoghurt", set()),
        ("Glutenfreie Spaghetti", set()),
        ("Vegane Butter", set()),
        # pork is no wine
        ("Schweinefilet", set()),
        ("Schweinebauch", set()),
        ("Wildschwein", set()),
        ("Rotwein", {"sulphites"}),
        # gluten the rules used to miss
        *[
            (word, {"gluten"})
            for word in (
                "Brötchen",
                "Penne",
                "Fusilli",
                "Tagliatelle",
                "Lasagne",
                "Makkaroni",
                "Gnocchi",
                "Tortellini",
                "Ravioli",
                "Blätterteig",
                "Toast",
                "Baguette",
                "Zwieback",
                "Keks",
                "Graupen",
                "Bier",
                "Malz",
                "Panko",
            )  # fmt: skip
        ],
        ("Glasnudeln", set()),
        ("Schweineschmalz", set()),
        # false positives
        ("Butternutkürbis", set()),
        ("Butterbohnen", set()),
        ("Austernpilze", set()),
        ("Zimtschnecke", set()),
        ("Muschelnudeln", {"gluten"}),
        ("Tintenfisch", {"molluscs"}),
        # milk and egg words that must be found, and look-alikes that must not
        ("Crème fraiche", {"milk"}),
        ("Creme fraîche", {"milk"}),
        ("Schmand", {"milk"}),
        ("Joghurt", {"milk"}),
        ("Magerquark", {"milk"}),
        ("Frischkäse", {"milk"}),
        ("Eigelb", {"eggs"}),
        ("Eiweiß", {"eggs"}),
        ("Eis", set()),
        ("Einkorn", {"gluten"}),
    ],
)
def test_exceptions_cut_a_compound_not_the_whole_text(text: str, expected: set[str]):
    assert allergens_of_line(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # a word like "vegan" counts for its own food only (audit of v1.17)
        ("2 Eier (oder veganer Ei-Ersatz)", {"eggs"}),
        ("200 g Butter oder Pflanzenmargarine", {"milk"}),
        ("250 ml Sahne oder pflanzliche Sahne", {"milk"}),
        ("400 ml Milch (oder Pflanzenmilch)", {"milk"}),
        ("1 EL Butter/Pflanzenöl", {"milk"}),
        ("Pflanzenöl und Butter", {"milk"}),
        ("Pflanzenöl, Butter", {"milk"}),
        ("Vegane Burger mit Käse", {"milk"}),
        ("200 g Mehl (für glutenfrei: Reismehl)", {"gluten"}),
        ("Mehl, bei Bedarf glutenfrei", {"gluten"}),
        ("Butter (oder vegan)", {"milk"}),
        ("Sahne (vegan oder normal)", {"milk"}),
        ("Butter oder Margarine (vegan)", {"milk"}),
        ("1 egg or 1 flax egg", {"eggs"}),
        ("butter or vegan butter", {"milk"}),
        # and for the one right before it: with something in between, one warning too many is better than one too few
        ("Milch, alternativ Reisdrink (vegan)", {"milk"}),
        ("Weizenmehl, ersatzweise Reismehl, glutenfrei", {"gluten"}),
        ("Butter, Marmelade (vegan)", {"milk"}),
        # a bare one describes the food before it
        ("Butter (vegan)", set()),
        ("Butter, vegan", set()),
        ("200 g Mehl (vegan und glutenfrei)", set()),
        ("Flour, gluten-free", set()),
        ("1 veganer Ei-Ersatz", set()),
        ("Soja- oder Hafermilch", {"soy", "gluten"}),
        ("half and half", {"milk"}),
        ("half & half", {"milk"}),
        # a food after "ohne" or "statt" is not in it
        ("Müsli ohne Nüsse", {"gluten"}),
        ("Kokosöl statt Butter", set()),
        ("curry paste without peanuts", set()),
        ("Milchfreie Margarine", set()),
        ("Nussfreies Pesto", {"milk"}),
        # accents do not matter
        ("Creme fraîche", {"milk"}),
        ("Béchamelsauce", {"milk", "gluten"}),
    ],
)
def test_a_line_with_several_foods(text: str, expected: set[str]):
    assert allergens_of_line(text) == expected


# Common ingredient words per allergen, each found on its own (audit of v1.17: most of them were missed)
COMMON = {
    "gluten": "Croissants, Löffelbiskuits, Biskuitboden, Weizentortillas, Tortillas, Wraps, Vollkornwraps, "
    "Maultaschen, "
    "Spekulatius, Lebkuchen, Brezeln, Brezn, Laugenstangen, Laugengebäck, Yufka, Rigatoni, Farfalle, Linguine, "
    "Cannelloni, Orecchiette, Udon, Ramen, Panade, panierte Schnitzel, Fischstäbchen, Waffeln, Pfannkuchen, Crêpes, "
    "Brioche, Ciabatta, Focaccia, Pita, Naan, Müsli, Granola, Tortenboden, Rührkuchen, Tortelloni, Knödel, Strudel, "
    "Hefezopf, Muffins, Donuts, Bagel, Croûtons, Grissini, Cornflakes, Frühlingsrollen, Baklava, Oreo-Kekse, "
    "Teriyakisauce, Hoisinsauce, Gluten, Toastscheiben, flour tortillas, pancakes, waffles, vermicelli, ladyfingers, "
    "pie crust, graham crumbs, matzo, Fettuccine, Pappardelle, Kritharaki, Maggi, Maggiwürze, Maggi-Würze",
    "eggs": "Eidotter, Dotter, Eischnee, Vollei, Baiser, Löffelbiskuits, Biskuitboden, Remoulade, Hollandaise, "
    "Sauce Béarnaise, Freilandei, Frischeinudeln, Omelett, Spätzle, Maultaschen, Eigelbe, Bio-Eier, Eipulver, "
    "Pfannkuchen, Crêpes, Waffeln, Brioche, Macarons, Amarettini, Schaumküsse, Sauce tartare, Caesar-Dressing, "
    "pancakes, "
    "ladyfingers, lemon curd",
    "fish": "Matjes, Anschovis, Rotbarsch, Wolfsbarsch, Scholle, Dorsch, Seelachs, Pangasius, Dorade, Saibling, "
    "Heilbutt, Steinbutt, Seezunge, Rotzunge, Seeteufel, Sprotten, Aal, Räucheraal, Hecht, Surimi, Rollmops, "
    "Rollmöpse, Bückling, Skrei, Wels, Rogen, Limande, Meeresfrüchte, Frutti di Mare, Dashi, Kimchi, seafood, "
    "flounder, "
    "catfish, sea bream, hake, plaice",
    "crustaceans": "Gambas, Meeresfrüchte, Frutti di Mare, Flusskrebse, Krustentierfond, Krupuk, rote "
    "Thai-Currypaste, seafood",
    "molluscs": "Calamares, Calamari, Pulpo, Sepia, Vongole, Meeresfrüchte, Frutti di Mare, Jakobsmuscheln, seafood",
    "milk": "Creme double, Crème double, Crème légère, Schlagobers, Obers, Béchamelsauce, Nutella, weiße Schokolade, "
    "white chocolate, Vanilleeis, Schokoladeneis, Eiscreme, Softeis, Edamer, Comté, Manchego, Provolone, Roquefort, "
    "Philadelphia, Mozarella, Tilsiter, Appenzeller, Leerdammer, Tzatziki, Zaziki, Labneh, Ayran, Lassi, Jogurt, "
    "Hollandaise, Karamellbonbons, Toffee, Dulce de leche, Cremefine, Panna Cotta, Obatzda, Pfannkuchen, Crêpes, "
    "Croissants, Brioche, Queso Fresco, Champignoncremesuppe, Karamellsauce, Alfredo-Sauce, Ranch-Dressing, pancakes",
    "nuts": "Nussmus, Nusskerne, Nutella, Nussmischung, gemahlene Nuss, Studentenfutter, Krokant, Amarettini, "
    "Amaretto, "
    "Macarons, Baklava, Frangipane, Dukkah, Walnusskerne, Cashewkerne, nut butter, mixed nuts",
    "soy": "Teriyakisauce, Teriyaki-Sauce, Hoisinsauce, Ponzu, Nutella, Gochujang, Natto, Ketjap Manis",
    "sesame": "Halva, Halwa, Gomasio, Zatar, Za'atar, Dukkah, Baba Ganoush, Hoisinsauce, Furikake",
    "celery": "Gemüsefond, Kalbsfond, Geflügelfond, Suppengemüse, Suppenpulver, Wurzelwerk, Soffritto, Demi-glace, "
    "vegetable stock",
    "sulphites": "getrocknete Aprikosen, getrocknete Feigen, getrocknete Cranberrys, Korinthen, Trockenpflaumen, "
    "Backpflaumen, Marsala, Wermut, Cidre, Crémant, Cava, Madeira, dried cranberries, prunes",
    "mustard": "Mostrich, Dijon-Dressing, piccalilli",
    "peanuts": "Satésauce, satay sauce, Erdnussmus",
}


@pytest.mark.parametrize(
    ("allergen", "word"), [(allergen, word) for allergen, words in COMMON.items() for word in words.split(", ")]
)
def test_common_words_are_found(allergen: str, word: str):
    assert allergen in allergens_of_line(word)


@pytest.mark.parametrize(
    ("allergen", "words"),
    [
        (
            "nuts",
            "Muskatnuss, Kokosnuss, Erdnuss, Erdmandeln, Butternusskürbis, zum Genuss, Kalbsnuss, Nussschinken, "
            "macaroni",
        ),
        (
            "milk",
            "Sahnesteif, Backrahmen, Butterfisch, Buttersalat, Butterpilze, Butternusskürbis, Cashewmilch, klassisch",
        ),
        ("milk", "Eiswaffeln, Haselnussmilch, Apfelbutter, apple butter, butternut squash"),
        ("celery", "Fondant, Käsefondue, Stockfisch, Stockbrot"),
        ("peanuts", "Guacamole"),
        ("soy", "Annatto"),
        ("sulphites", "Branntweinessig"),
        ("eggs", "Leindotteröl, Reis, Eiswaffeln, Eiersatz, Ei-Ersatz, macaroni, laktosefreier Joghurt"),
        (
            "gluten",
            "Reiswaffeln, Maistortillas, corn tortillas, Tortilla-Chips, rice vermicelli, Lebkuchengewürz, Pitahaya",
        ),
        ("gluten", "Spaghettikürbis, Muffinförmchen, Pastasauce, Maggikraut, Maggi-Kraut"),
        ("fish", "Aalto, Welsh onion, Butter"),
    ],
)
def test_lookalikes_are_not_flagged(allergen: str, words: str):
    assert [word for word in words.split(", ") if allergen in allergens_of_line(word)] == []


NOTES = (
    "fein gehackt, halbiert, geviertelt, in Scheiben, in Streifen, in feine Würfel geschnitten, geschält, entkernt, "
    "zimmerwarm, geschmolzen, zum Einfetten, für die Form, für den Teig, für das Nudelwasser, nach Belieben, "
    "abgetropft, aus der Dose, gerieben, grob gemahlen, zerdrückt, getrocknet, frisch, tiefgekühlt, aufgetaut, "
    "gehobelt, ungesalzen, zum Probieren, zum Bestreuen, zum Garnieren, nach Geschmack, klassisch, "
    "Saft zweier Zitronen, mit Schale, am Stück, angeröstet, eingeweicht, zum Anbraten, etwas mehr zum Servieren, "
    "halved, finely chopped, at room temperature, for the air fryer, for dusting, for greasing, to taste, thinly "
    "sliced, peeled, rinsed, drained, melted, for the dough, optional, plus more for serving"
)


@pytest.mark.parametrize("note", NOTES.split(", "))
def test_a_usual_note_names_no_allergen(note: str):
    assert allergens_of_line(f"Zucker, {note}") == set()


def found(*lines: RecipeIngredient, corrections: dict | None = None) -> dict[str, list[str]]:
    """The allergens of LINES with the texts they come from."""
    return {hit.allergen: hit.lines for hit in lines_allergens(None, lines, corrections or {})}


def food_line(food: str, note: str) -> RecipeIngredient:
    return RecipeIngredient(quantity=None, food=IngredientFoodCreate(name=food), note=note)


def test_the_note_is_read_with_the_food():
    assert found(food_line("Schokolade", "mit Haselnüssen")) == {"nuts": ["Schokolade mit Haselnüssen"]}
    assert set(found(food_line("Öl", "Sesamöl"))) == {"sesame"}
    assert set(found(food_line("Butter", "oder Pflanzenmargarine"))) == {"milk"}
    assert found(food_line("Butter", "vegan")) == {}
    assert found(food_line("Mehl", "glutenfrei")) == {}


def test_a_recipe_used_as_an_ingredient_is_searched_too():
    nut_paste = RecipeDraft(id=uuid4(), name="Paste", recipe_ingredient=[RecipeIngredient(note="30 g Cashewkerne")])
    pesto = RecipeDraft(
        id=uuid4(),
        name="Grüne Soße",
        recipe_ingredient=[
            RecipeIngredient(note="50 g Parmesan"),
            RecipeIngredient(note="", referenced_recipe=nut_paste),
        ],
    )
    line = RecipeIngredient(quantity=1, note="", referenced_recipe=pesto)
    assert found(line) == {"milk": ["1 Grüne Soße"], "nuts": ["1 Grüne Soße"]}
    # what the family corrected in that recipe holds here too
    corrections = {pesto.id: {"milk": False}, nut_paste.id: {"sesame": True}}
    assert set(found(line, corrections=corrections)) == {"nuts", "sesame"}


def test_corrections_and_order():
    recipe_id = uuid4()
    lines = [
        RecipeIngredient(note="200 ml Milch"),
        RecipeIngredient(note="Salz", food=IngredientFoodCreate(name="Haselnüsse")),
        RecipeIngredient(note="1 Prise Salz"),
    ]
    hits = lines_allergens(recipe_id, lines, {recipe_id: {"milk": False, "sesame": True}, uuid4(): {"fish": True}})
    assert [(hit.allergen, hit.corrected) for hit in hits] == [("milk", False), ("nuts", None), ("sesame", True)]
