from flask import Flask, request, jsonify, render_template
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin

app = Flask(__name__, template_folder="templates")

# Homepage
@app.route("/")
def home():
    return render_template("index.html")

# API endpoint
@app.route("/api", methods=["POST", "GET", "HEAD"])
def check_site():
    if request.method != "POST":
        return jsonify({"message": "Send a POST request with URL"}), 200

    try:
        data = request.get_json()
        url = data.get("url", "").strip()
        if not url.startswith("http"):
            url = "http://" + url

        # Fetch page
        try:
            response = requests.get(url, timeout=10)
            html = response.text
        except:
            return jsonify({"error": "Unable to fetch the URL"}), 500

        soup = BeautifulSoup(html, "html.parser")

        # Posts count & word count (basic)
        posts = soup.find_all(["article", "h2", "h3"])  # simple heuristic
        post_data = []
        for post in posts[:50]:  # max 50
            text = post.get_text(strip=True)
            word_count = len(text.split())
            post_data.append({"title": text[:30]+"..." if len(text)>30 else text, "words": word_count})

        # Pages detection
        links = [a.get("href") for a in soup.find_all("a", href=True)]
        about_page = any("about" in l.lower() for l in links)
        contact_page = any("contact" in l.lower() for l in links)
        privacy_page = any("privacy" in l.lower() for l in links)

        # SEO detection
        meta_desc = soup.find("meta", attrs={"name":"description"})
        h1_tag = bool(soup.find("h1"))

        # Mobile friendly (basic check)
        mobile_friendly = bool(soup.find("meta", attrs={"name":"viewport"}))

        # Domain check
        parsed_url = urlparse(url)
        hostname = parsed_url.hostname.lower() if parsed_url.hostname else ""
        is_com = hostname.endswith(".com") and not hostname.endswith(".blogspot.com")

        result = {
            "url": url,
            "minimum_articles": len(post_data),
            "minimum_words": post_data,
            "has_about_page": about_page,
            "has_contact_page": contact_page,
            "has_privacy_policy": privacy_page,
            "missing_meta_description": not bool(meta_desc),
            "h1_present": h1_tag,
            "mobile_friendly": mobile_friendly,
            "is_com_domain": is_com
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)