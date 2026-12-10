import csv
import random

random.seed(42)
PER_DOMAIN = 6250

D = {
"technology": {
 "software": (["the development team", "a startup engineer", "our backend developers", "the open source community", "a junior programmer", "the platform group"],
   ["deployed", "refactored", "debugged", "released", "optimized", "documented"],
   ["a new web application", "the payment API", "a mobile app update", "the database schema", "a microservice architecture", "the login module"],
   ["after weeks of code review", "to reduce application crashes", "using automated testing", "before the product launch", "with better error handling", "to improve response time"]),
 "ai": (["researchers", "the machine learning team", "a data scientist", "the AI lab", "engineers at the company", "a university group"],
   ["trained", "evaluated", "fine tuned", "published", "benchmarked", "compared"],
   ["a neural network", "a language model", "an image recognition system", "a recommendation algorithm", "a chatbot", "a speech recognition model"],
   ["on millions of examples", "to cut prediction errors", "with limited computing power", "and shared the results openly", "using GPU clusters", "to detect patterns in data"]),
 "security": (["the security analyst", "IT administrators", "a cybersecurity firm", "the network team", "an ethical hacker", "the compliance officer"],
   ["patched", "detected", "investigated", "blocked", "encrypted", "audited"],
   ["a ransomware attack", "a vulnerable server", "suspicious login attempts", "a phishing campaign", "customer passwords", "the corporate firewall"],
   ["before data was stolen", "within a few hours", "after an alert from monitoring tools", "to protect user privacy", "following a breach report", "using two factor authentication"]),
 "hardware": (["the manufacturer", "a hardware reviewer", "chip designers", "the company", "a gadget maker", "the engineering team"],
   ["unveiled", "tested", "shipped", "redesigned", "benchmarked", "recalled"],
   ["a faster processor", "a lightweight laptop", "a foldable smartphone", "a wireless earbud model", "a gaming console", "a solid state drive"],
   ["with longer battery life", "at a lower price point", "featuring a sharper display", "after supply chain delays", "with improved cooling", "for the holiday season"]),
},
"health": {
 "medicine": (["the physician", "a family doctor", "the hospital staff", "a medical researcher", "the clinic", "a specialist"],
   ["prescribed", "recommended", "monitored", "reviewed", "administered", "approved"],
   ["a new antibiotic", "a blood pressure medication", "a vaccine schedule", "pain relief treatment", "a diabetes therapy", "an allergy drug"],
   ["after a careful diagnosis", "to relieve symptoms quickly", "with minimal side effects", "following clinical trials", "for patients with chronic illness", "during the checkup"]),
 "fitness": (["a personal trainer", "the gym instructor", "a marathon runner", "the wellness coach", "an athlete in recovery", "the yoga teacher"],
   ["designed", "followed", "recommended", "completed", "adjusted", "tracked"],
   ["a strength training routine", "a daily cardio workout", "a stretching program", "a weight loss plan", "a flexibility session", "an endurance schedule"],
   ["to build muscle safely", "three times every week", "to improve heart health", "with proper warm up", "to avoid injury", "for better stamina"]),
 "mental": (["the therapist", "a counselor", "the support group", "a psychologist", "the school nurse", "a mindfulness teacher"],
   ["taught", "discussed", "introduced", "practiced", "explained", "encouraged"],
   ["breathing exercises", "stress management skills", "a sleep routine", "meditation techniques", "coping strategies for anxiety", "healthy daily habits"],
   ["to reduce tension", "during weekly sessions", "to improve emotional wellbeing", "for people feeling overwhelmed", "with patience and care", "to support recovery"]),
 "nutrition": (["the dietitian", "a nutrition expert", "the health magazine", "a pediatrician", "the community clinic", "a wellness blogger"],
   ["advised", "explained", "promoted", "compared", "warned about", "suggested"],
   ["a balanced diet", "vitamin rich vegetables", "low sugar snacks", "more daily fiber", "healthy cooking oils", "enough drinking water"],
   ["to lower cholesterol", "for growing children", "to maintain a healthy weight", "to boost immunity", "during pregnancy", "in older adults"]),
},
"sports": {
 "football": (["the striker", "the home team", "the coach", "the goalkeeper", "a young midfielder", "the club"],
   ["scored", "defended", "signed", "won", "lost", "celebrated"],
   ["a late equalizer", "the league title", "a penalty kick", "a new contract", "the cup final", "a crucial away match"],
   ["in front of a packed stadium", "after extra time", "despite a red card", "in the final minutes", "during the derby", "at the end of the season"]),
 "cricket": (["the opening batsman", "the captain", "a fast bowler", "the visiting side", "the spinner", "the wicketkeeper"],
   ["hit", "claimed", "chased", "defended", "scored", "dismissed"],
   ["a brilliant century", "five wickets", "a tough target", "a low total", "the series decider", "a quick half century"],
   ["on a turning pitch", "under the floodlights", "in the final over", "against a strong attack", "during the test match", "in front of home crowds"]),
 "athletics": (["the sprinter", "an Olympic swimmer", "the marathon winner", "a young gymnast", "the national champion", "the relay squad"],
   ["broke", "qualified for", "trained for", "won", "set", "missed"],
   ["a world record", "the final heat", "a gold medal", "the national trials", "a personal best", "the podium"],
   ["after months of preparation", "by a fraction of a second", "despite a recent injury", "at the championship meet", "in perfect weather", "to the delight of fans"]),
 "basketball": (["the point guard", "the visiting team", "a rookie forward", "the head coach", "the center", "the franchise"],
   ["dunked", "traded", "hit", "led", "defended", "won"],
   ["a buzzer beater", "a three pointer", "the playoff series", "a star player", "the championship game", "a double double"],
   ["in overtime", "during the fourth quarter", "on the road", "in a thrilling finish", "after a long losing streak", "for the third time this month"]),
},
"finance": {
 "banking": (["the central bank", "a local bank", "the lender", "the regulator", "a credit union", "the finance ministry"],
   ["raised", "lowered", "approved", "announced", "reviewed", "tightened"],
   ["interest rates", "home loan terms", "savings account rules", "credit card limits", "lending standards", "mortgage approvals"],
   ["to control inflation", "for small business owners", "after the policy meeting", "to support borrowers", "amid economic uncertainty", "starting next quarter"]),
 "markets": (["investors", "the stock exchange", "a fund manager", "market analysts", "the index", "traders"],
   ["bought", "sold", "tracked", "predicted", "rallied on", "reacted to"],
   ["technology shares", "government bonds", "the quarterly earnings report", "commodity prices", "an index fund", "currency movements"],
   ["during volatile trading", "ahead of the earnings season", "as share prices climbed", "after a sharp decline", "for long term growth", "despite recession fears"]),
 "personal": (["a financial planner", "the household", "a young professional", "the retiree", "a couple", "the advisor"],
   ["saved", "budgeted", "invested", "paid off", "planned", "compared"],
   ["monthly expenses", "a retirement fund", "student loan debt", "an emergency fund", "insurance premiums", "tax deductions"],
   ["to reach financial goals", "before the tax deadline", "with a strict spending plan", "to avoid unnecessary debt", "for the children's education", "over ten years"]),
 "business": (["the startup", "the accountant", "the company", "a venture capital firm", "the chief financial officer", "a small shop owner"],
   ["reported", "raised", "audited", "forecast", "cut", "expanded"],
   ["annual revenue", "new funding", "operating costs", "profit margins", "the balance sheet", "cash flow"],
   ["after a strong quarter", "to attract investors", "during the fiscal year", "amid rising expenses", "to stay profitable", "before the merger"]),
},
"travel": {
 "flights": (["the airline", "a frequent traveler", "the airport authority", "a budget carrier", "the tourism board", "a travel agent"],
   ["canceled", "booked", "delayed", "launched", "upgraded", "rescheduled"],
   ["a direct flight", "an overseas ticket", "the departure schedule", "a new international route", "a boarding pass", "the luggage allowance"],
   ["because of bad weather", "at a discounted fare", "during the holiday rush", "for summer tourists", "with short notice", "to reduce waiting time"]),
 "destinations": (["a backpacker", "the tour guide", "a family of four", "the travel blogger", "honeymoon couples", "a group of friends"],
   ["explored", "visited", "recommended", "photographed", "enjoyed", "discovered"],
   ["ancient temples", "a quiet beach resort", "mountain hiking trails", "a historic old town", "a national park", "local street markets"],
   ["during the off season", "on a tight budget", "for a relaxing vacation", "with stunning views", "over a long weekend", "far from the crowds"]),
 "hotels": (["the hotel manager", "a guest", "the resort", "a travel reviewer", "the hostel owner", "the concierge"],
   ["offered", "reviewed", "reserved", "renovated", "praised", "complained about"],
   ["a spacious suite", "the breakfast buffet", "an ocean view room", "free airport pickup", "the swimming pool", "late checkout"],
   ["at a fair price", "for business travelers", "during peak season", "with friendly service", "after the renovation", "near the city center"]),
 "transport": (["commuters", "the city council", "a tourist", "the railway operator", "the bus company", "a local driver"],
   ["rode", "expanded", "replaced", "waited for", "purchased", "praised"],
   ["the metro line", "a high speed train", "a day pass", "the airport shuttle", "a rental scooter", "the ferry service"],
   ["to avoid traffic", "during rush hour", "for easy sightseeing", "with cheaper fares", "across the whole region", "every morning"]),
},
"food": {
 "cooking": (["the chef", "a home cook", "the baker", "my grandmother", "a food blogger", "the culinary student"],
   ["roasted", "simmered", "whisked", "prepared", "seasoned", "baked"],
   ["a creamy tomato soup", "fresh homemade bread", "a spicy curry", "a vegetable stir fry", "a chocolate cake", "golden fried chicken"],
   ["with fresh herbs", "on low heat for an hour", "using a family recipe", "until perfectly tender", "for the weekend dinner", "with a pinch of salt"]),
 "restaurants": (["the restaurant", "a food critic", "the owner", "diners", "the head waiter", "a local cafe"],
   ["served", "reviewed", "opened", "praised", "added", "closed"],
   ["a seasonal tasting menu", "authentic wood fired pizza", "a fresh seafood platter", "a vegan brunch", "an award winning dessert", "street style noodles"],
   ["downtown this spring", "with generous portions", "at reasonable prices", "after a long renovation", "to enthusiastic customers", "with friendly service"]),
 "ingredients": (["farmers", "the grocery store", "the market vendor", "a nutrition writer", "the spice merchant", "an organic grower"],
   ["harvested", "stocked", "sold", "imported", "stored", "recommended"],
   ["ripe mangoes", "fresh basil", "whole grain rice", "olive oil", "wild mushrooms", "aromatic spices"],
   ["during the harvest season", "at local markets", "for home kitchens", "at lower prices", "straight from the farm", "in small batches"]),
 "beverages": (["the barista", "a tea farmer", "the coffee roaster", "a juice bar", "the brewery", "a sommelier"],
   ["brewed", "blended", "poured", "introduced", "tasted", "roasted"],
   ["a strong espresso", "iced green tea", "a fresh fruit smoothie", "craft lemonade", "a rich dark roast", "masala chai"],
   ["for the morning crowd", "with a smooth finish", "using local beans", "on a hot afternoon", "with natural sweetness", "from a new blend"]),
},
"education": {
 "school": (["the teacher", "the principal", "primary students", "the parents", "a class of pupils", "the school board"],
   ["introduced", "assigned", "graded", "organized", "revised", "discussed"],
   ["a new reading program", "weekly homework", "the final exam papers", "a science fair", "the class timetable", "a math lesson"],
   ["to improve learning outcomes", "before the end of term", "with interactive activities", "for younger children", "after parent feedback", "throughout the semester"]),
 "university": (["the professor", "graduate students", "the dean", "a research scholar", "the admissions office", "the department"],
   ["published", "enrolled in", "supervised", "awarded", "announced", "completed"],
   ["a doctoral thesis", "a scholarship program", "a semester course", "a research grant", "the entrance requirements", "an undergraduate degree"],
   ["at the main campus", "after years of study", "for talented applicants", "in the engineering faculty", "with strong results", "this academic year"]),
 "online": (["the instructor", "a self taught learner", "the platform", "working adults", "a bootcamp student", "the course creator"],
   ["completed", "launched", "streamed", "recommended", "earned", "followed"],
   ["a video tutorial series", "an online certification", "a coding course", "a language learning app", "a free lecture", "a career skills program"],
   ["at their own pace", "from home", "during evenings and weekends", "to switch careers", "with lifetime access", "using only a laptop"]),
 "exams": (["the student", "the tutor", "the examination board", "a coaching center", "the candidate", "the study group"],
   ["prepared for", "revised for", "passed", "struggled with", "scheduled", "retook"],
   ["the entrance test", "the board exams", "a difficult chemistry paper", "the final assessment", "an aptitude test", "the qualifying round"],
   ["with daily practice papers", "after months of revision", "under time pressure", "using past questions", "to secure admission", "with strong determination"]),
},
"automotive": {
 "cars": (["the carmaker", "a dealership", "the auto reviewer", "the driver", "the manufacturer", "a car enthusiast"],
   ["launched", "reviewed", "tested", "recalled", "priced", "unveiled"],
   ["a compact sedan", "a family SUV", "a sporty coupe", "a luxury automobile", "a budget hatchback", "a new pickup truck"],
   ["with improved fuel economy", "after a safety inspection", "at the motor show", "with a quieter cabin", "for city driving", "at a competitive price"]),
 "electric": (["the automaker", "an electric vehicle owner", "the charging network", "the government", "a battery engineer", "the utility company"],
   ["installed", "charged", "subsidized", "developed", "expanded", "tested"],
   ["fast charging stations", "an electric car battery", "a hybrid vehicle", "the driving range", "a home charger", "zero emission vehicles"],
   ["to cut pollution", "along major highways", "for longer trips", "with new incentives", "within ten minutes", "across the country"]),
 "maintenance": (["the mechanic", "the service center", "a car owner", "the garage", "a technician", "the roadside team"],
   ["replaced", "inspected", "repaired", "serviced", "diagnosed", "adjusted"],
   ["the brake pads", "the engine oil", "a worn tire", "the car battery", "the transmission", "the air filter"],
   ["during routine maintenance", "to prevent breakdowns", "before a long road trip", "at a fair cost", "after a warning light appeared", "for smoother driving"]),
 "motorcycles": (["the rider", "a motorcycle club", "the bike maker", "a touring biker", "the racing team", "a dealer"],
   ["rode", "launched", "customized", "tested", "sold", "serviced"],
   ["a powerful motorbike", "a commuter scooter", "an adventure touring bike", "a racing machine", "a classic cruiser", "a lightweight helmet"],
   ["across mountain roads", "with better handling", "for daily commuting", "on the weekend ride", "with an upgraded engine", "after the safety briefing"]),
},
}

TEMPLATES = [
    "{S} {V} {O} {C}.",
    "{C2} {s} {v} {O}.",
    "{S} {V} {O}, and {s2} {v2} {O2} {C}.",
    "According to reports, {s} {v} {O} {C}.",
    "Later, {s} {v} {O}, {C}.",
    "Many people noticed that {s} {v} {O} {C}.",
    "In a recent update, {S} {V} {O} {C}.",
]

def cap(t):
    return t[0].upper() + t[1:]

def sentence(sub):
    subj, verbs, objs, ctx = sub
    s, s2 = random.choice(subj), random.choice(subj)
    v, v2 = random.choice(verbs), random.choice(verbs)
    o, o2 = random.choice(objs), random.choice(objs)
    c, c2 = random.choice(ctx), random.choice(ctx)
    t = random.choice(TEMPLATES)
    out = t.format(S=cap(s), s=s, s2=s2, V=v, v=v, v2=v2, O=o, O2=o2, C=c, C2=cap(c2))
    return out

def make_doc(sub):
    n = random.randint(3, 5)
    text = " ".join(sentence(sub) for _ in range(n))
    title = cap(random.choice(sub[0])) + " " + random.choice(sub[1]) + " " + random.choice(sub[2])
    return title, text

rows, seen = [], set()
for domain, subs in D.items():
    names = list(subs)
    count = 0
    while count < PER_DOMAIN:
        name = names[count % len(names)]
        title, text = make_doc(subs[name])
        if text in seen:
            continue
        seen.add(text)
        rows.append([title, text, domain, name])
        count += 1

random.shuffle(rows)

# Keyword extraction: top-N TF-IDF terms of each document (stop words removed)
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

TOP_N = 5
vec = TfidfVectorizer(stop_words="english", token_pattern=r"(?u)\b[a-zA-Z]{3,}\b")
matrix = vec.fit_transform([r[1] for r in rows])
vocab = np.array(vec.get_feature_names_out())


def top_keywords(i):
    row = matrix.getrow(i)
    idx, vals = row.indices, row.data
    order = sorted(range(len(idx)), key=lambda j: (-vals[j], vocab[idx[j]]))[:TOP_N]
    return ", ".join(vocab[idx[j]] for j in order)


with open("data/raw/semantic_search_dataset.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["doc_id", "title", "text", "category", "keywords"])
    for i, r in enumerate(rows):
        w.writerow([i + 1, r[0], r[1], r[2], top_keywords(i)])
print(len(rows))
