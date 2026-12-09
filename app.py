from flask import Flask, render_template, request

from src.pipeline.predict_pipeline import CustomData, PredictPipeline

app = Flask(__name__)

PLATFORMS = [
    "2600", "3DO", "3DS", "DC", "DS", "GB", "GBA", "GC", "GEN", "GG",
    "N64", "NES", "NG", "PC", "PCFX", "PS", "PS2", "PS3", "PS4", "PSP",
    "PSV", "SAT", "SCD", "SNES", "TG16", "WS", "Wii", "WiiU", "X360",
    "XB", "XOne",
]
GENRES = [
    "Action", "Adventure", "Fighting", "Misc", "Platform", "Puzzle",
    "Racing", "Role-Playing", "Shooter", "Simulation", "Sports", "Strategy",
]
PUBLISHERS = [
    "Electronic Arts", "Activision", "Namco Bandai Games", "Ubisoft",
    "Konami Digital Entertainment", "THQ", "Nintendo",
    "Sony Computer Entertainment", "Sega", "Take-Two Interactive",
    "Capcom", "Atari", "Tecmo Koei", "Square Enix",
    "Warner Bros. Interactive Entertainment", "Disney Interactive Studios",
    "Microsoft Game Studios", "Eidos Interactive", "Midway Games",
    "505 Games",
]


@app.route("/")
def home():
    return render_template(
        "index.html",
        platforms=PLATFORMS,
        genres=GENRES,
        publishers=PUBLISHERS,
    )


@app.route("/predict", methods=["POST"])
def predict():
    try:
        form = request.form
        year = form.get("Year", type=int)
        if year is None or year < 1980 or year > 2025:
            raise ValueError("Year must be between 1980 and 2025.")

        platform = form.get("Platform")
        genre = form.get("Genre")
        publisher = form.get("Publisher")
        if not platform or not genre or not publisher:
            raise ValueError("Platform, Genre, and Publisher are required.")

        data = CustomData(
            Platform=platform,
            Year=year,
            Genre=genre,
            Publisher=publisher,
        )
        input_df = data.to_dataframe()
        prediction = PredictPipeline().predict(input_df)

        return render_template(
            "index.html",
            platforms=PLATFORMS,
            genres=GENRES,
            publishers=PUBLISHERS,
            result=round(prediction, 3),
            platform=platform,
            year=year,
            genre=genre,
            publisher=publisher,
        )
    except Exception as e:
        return render_template(
            "index.html",
            platforms=PLATFORMS,
            genres=GENRES,
            publishers=PUBLISHERS,
            error=str(e),
        ), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
