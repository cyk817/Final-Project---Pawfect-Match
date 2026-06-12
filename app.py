from flask import Flask, render_template, request
from dotenv import load_dotenv
import os
import requests

load_dotenv()

app = Flask(__name__)

API_KEY = os.getenv("RESCUEGROUPS_API_KEY")

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/survey")
def survey():
    return render_template("survey.html")

def infer_energy(description):
    if not description:
        return "medium"
    
    description = description.lower()

    high_words = ["active", "energetic", "playful", "running", "adventure", "hiking", "outgoing"]
    low_words = ["calm", "quiet", "gentle", "relaxed", "laid back"]

    for word in high_words:
        if word in description:
            return "high"
        
    for word in low_words:
        if word in description:
            return "low"
    
    return "medium"


def calculate_match (user, dog):
    score = 0

    if(user["gender"] == "no_preference" or user["gender"] == dog["gender"]):
        score += 20

    if(user["size"] == "no_preference" or user["size"] == dog["size"]):
        score += 30

    breed_pref = user["breed"].strip().lower()

    if breed_pref == "":
        score += 20
    elif breed_pref in dog["breed"].lower():
        score += 20

    if user["energy"] == dog["energy"]:
        score += 30

    return score 

@app.route("/results", methods=["POST"])
def results():

    user = {
        "gender": request.form.get("gender", "").lower(),
        "size": request.form.get("size", "").lower(),
        "breed": request.form.get("breed", ""),
        "energy": request.form.get("energy", "").lower()
    }

    url = "https://api.rescuegroups.org/v5/public/animals/search/available"

    headers = {
        "Authorization": API_KEY,
        "Content-Type": "application/vnd.api+json"
    }

    payload = {
        "data": {
            "filters": [
                {
                    "fieldName": "species.singular",
                    "operation": "equals",
                    "criteria": "Dog"

                }
            ]
        }
    }

    dogs = []

    try:
        response = requests.post(url, headers=headers, json=payload)

        print("Status Code:", response.status_code)

        if(response.status_code) == 200:
            data = response.json()

            for animal in data.get("data", []):
                attr = animal.get("attributes", {})

                description = attr.get("descriptionText", "")

                dog = {
                    "name": attr.get("name", "Unknown"),
                    "breed": attr.get("breedPrimary", "Unknown"),
                    "age": attr.get("ageString", "Unknown"),
                    "gender": attr.get("sex", "").lower(),
                    "size": attr.get("sizeGroup", "").lower(),
                    "energy": infer_energy(description),
                    "description": description,
                    "photo": (attr.get("pictureThumbnailUrl") or attr.get("pictureUrl")), 
                    "reasons": []
                }

                if (user["gender"] != "no_preference" and user["gender"] == dog["gender"]):
                    dog["reasons"].append("Matches your gender preference")

                if (user["size"] != "no_preference" and user["size"] == dog["size"]):
                    dog["reasons"].append("Matches your size preference")

                if (user["energy"] == dog["energy"]):
                    dog["reasons"].append("Matches your preferred energy level")

                breed_pref = user["breed"].strip().lower()

                if(breed_pref != "" and breed_pref in dog["breed"].lower()):
                    dog["reasons"].append("Matches your breed preference")
                
                dog["score"] = calculate_match(user, dog)

                dogs.append(dog)

    except Exception as e:
        print("ERROR:", e)

    dogs = sorted(dogs, key=lambda dog: dog["score"], reverse=True)

    print("\nTOP MATCHES:")

    for dog in dogs[:5]:
        print(dog["name"], dog["score"], dog["gender"], dog["size"], dog["energy"])

    return render_template("results.html", dogs=dogs)

if __name__ == "__main__":
    app.run(debug=True)