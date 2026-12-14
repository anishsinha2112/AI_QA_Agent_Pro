import time

import requests
from bs4 import BeautifulSoup
from .gemini_client import client



# -------------------------------------
# Website Scanner
# -------------------------------------
def _has_accessible_name(element, soup):
    if any(element.get(attribute, "").strip() for attribute in ("aria-label", "aria-labelledby", "title")):
        return True

    if element.name == "input":
        input_type = element.get("type", "text").lower()
        if input_type in {"hidden", "submit", "reset", "button"}:
            return True
        if input_type == "image" and element.get("alt", "").strip():
            return True
        element_id = element.get("id")
        if element_id and soup.find("label", attrs={"for": element_id}):
            return True
        return element.find_parent("label") is not None

    if element.get_text(" ", strip=True):
        return True

    return any(
        image.get("alt", "").strip()
        for image in element.find_all("img")
    )


def _describe_elements(elements):
    descriptions = []
    for index, element in enumerate(elements[:8], start=1):
        description = f"{index}. <{element.name}>"
        element_id = element.get("id")
        if element_id:
            description += f" id='{element_id}'"
        source = element.get("src") or element.get("href")
        if source:
            source = str(source)
            if len(source) > 90:
                source = f"{source[:87]}..."
            description += f" ({source})"
        descriptions.append(description)

    if len(elements) > len(descriptions):
        descriptions.append(f"and {len(elements) - len(descriptions)} more")
    return "; ".join(descriptions)


def scan_website(url):
    try:
        started_at = time.perf_counter()
        response = requests.get(url, timeout=10)
        response_time_ms = round((time.perf_counter() - started_at) * 1000)

        soup = BeautifulSoup(response.text, "html.parser")
        html = soup.find("html")
        checks = {"seo": [], "accessibility": [], "performance": []}

        def add_check(category, status, title, details, recommendation=""):
            checks[category].append({
                "status": status,
                "title": title,
                "details": details,
                "recommendation": recommendation,
            })

        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        if not title:
            add_check("seo", "error", "Page title is missing", "No non-empty <title> was found.", "Add a concise, unique title to the document head.")
        elif len(title) > 60:
            add_check("seo", "warning", "Page title may be too long", f"The title is {len(title)} characters long.", "Consider keeping the title near 50-60 characters so it is less likely to be truncated in search results.")
        else:
            add_check("seo", "pass", "Page title is present", f"Found a {len(title)}-character page title.")

        description_tag = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "description"})
        description = description_tag.get("content", "").strip() if description_tag else ""
        if not description:
            add_check("seo", "warning", "Meta description is missing", "No non-empty meta description was found.", "Add a distinct description summarizing the page content.")
        elif len(description) > 160:
            add_check("seo", "warning", "Meta description may be too long", f"The description is {len(description)} characters long.", "Consider shortening it to around 150-160 characters.")
        else:
            add_check("seo", "pass", "Meta description is present", f"Found a {len(description)}-character meta description.")

        headings = soup.find_all("h1")
        if not headings:
            add_check("seo", "warning", "Primary heading is missing", "No <h1> heading was found.", "Add one clear <h1> describing the page's main topic.")
        elif len(headings) > 1:
            add_check("seo", "warning", "Multiple primary headings found", f"Found {len(headings)} <h1> headings.", "Use a single primary page heading and structure subsections with lower heading levels.")
        else:
            add_check("seo", "pass", "Primary heading is present", "Found one <h1> heading.")

        canonical = soup.find("link", rel="canonical")
        if canonical and canonical.get("href", "").strip():
            add_check("seo", "pass", "Canonical URL is present", f"Canonical URL: {canonical['href']}")
        else:
            add_check("seo", "warning", "Canonical URL is missing", "No canonical link was found.", "Add a canonical link when this page has a preferred public URL.")

        viewport = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "viewport"})
        if viewport:
            add_check("seo", "pass", "Viewport metadata is present", "A viewport meta tag was found.")
        else:
            add_check("seo", "warning", "Viewport metadata is missing", "No viewport meta tag was found.", "Add a responsive viewport meta tag for mobile browsers.")

        language = html.get("lang", "").strip() if html else ""
        if language:
            add_check("seo", "pass", "Document language is declared", f"Document language: {language}.")
            add_check("accessibility", "pass", "Document language is declared", f"Document language: {language}.")
        else:
            add_check("seo", "warning", "Document language is missing", "The <html> element has no lang attribute.", "Set the document language, for example lang='en'.")
            add_check("accessibility", "error", "Document language is missing", "The <html> element has no lang attribute.", "Set the document language so assistive technology can pronounce content correctly.")

        images_without_alt = [image for image in soup.find_all("img") if not image.has_attr("alt")]
        if images_without_alt:
            add_check(
                "accessibility", "error", "Images are missing alt attributes",
                f"Found {len(images_without_alt)} image(s) without alt attributes: {_describe_elements(images_without_alt)}.",
                "Add descriptive alt text to informative images. Use alt='' only for decorative images.",
            )
        else:
            add_check("accessibility", "pass", "Images have alt attributes", f"Checked {len(soup.find_all('img'))} image(s); each has an alt attribute.")

        controls = [
            control for control in soup.find_all(["input", "textarea", "select"])
            if not (control.name == "input" and control.get("type", "text").lower() in {"hidden", "submit", "reset", "button"})
            and not _has_accessible_name(control, soup)
        ]
        if controls:
            add_check(
                "accessibility", "error", "Form controls lack accessible labels",
                f"Found {len(controls)} unlabeled control(s): {_describe_elements(controls)}.",
                "Associate each control with a <label>, aria-label, or valid aria-labelledby reference.",
            )
        else:
            add_check("accessibility", "pass", "Form controls have accessible names", "No unlabeled input, textarea, or select controls were found.")

        unnamed_buttons = [button for button in soup.find_all("button") if not _has_accessible_name(button, soup)]
        if unnamed_buttons:
            add_check(
                "accessibility", "error", "Buttons lack accessible names",
                f"Found {len(unnamed_buttons)} unnamed button(s): {_describe_elements(unnamed_buttons)}.",
                "Add visible button text, an aria-label, or an accessible name from child content.",
            )
        else:
            add_check("accessibility", "pass", "Buttons have accessible names", f"Checked {len(soup.find_all('button'))} button(s).")

        unnamed_links = [link for link in soup.find_all("a") if not _has_accessible_name(link, soup)]
        if unnamed_links:
            add_check(
                "accessibility", "error", "Links lack accessible names",
                f"Found {len(unnamed_links)} unnamed link(s): {_describe_elements(unnamed_links)}.",
                "Add descriptive link text or an accessible label; icon-only links need an aria-label.",
            )
        else:
            add_check("accessibility", "pass", "Links have accessible names", f"Checked {len(soup.find_all('a'))} link(s).")

        response_bytes = len(response.content)
        if response.status_code >= 400:
            add_check("performance", "warning", "Website returned an HTTP error", f"The page returned HTTP {response.status_code}.", "Check the URL and server response before assessing page quality.")
        else:
            add_check("performance", "pass", "Website returned successfully", f"HTTP {response.status_code}.")

        if response_time_ms > 3000:
            add_check("performance", "error", "Slow HTML response", f"The initial HTML request took {response_time_ms} ms.", "Review server response time, caching, and backend work. This measures the HTML request only, not browser rendering or Core Web Vitals.")
        elif response_time_ms > 1500:
            add_check("performance", "warning", "HTML response could be faster", f"The initial HTML request took {response_time_ms} ms.", "Review server response time and caching. This measures the HTML request only, not browser rendering or Core Web Vitals.")
        else:
            add_check("performance", "pass", "HTML response time is within the basic threshold", f"The initial HTML request took {response_time_ms} ms.")

        if response_bytes > 1_500_000:
            add_check("performance", "warning", "HTML document is large", f"Downloaded {response_bytes:,} bytes of HTML.", "Reduce unnecessary markup and embedded content. This does not include images, scripts, or other assets.")
        else:
            add_check("performance", "pass", "HTML document size is within the basic threshold", f"Downloaded {response_bytes:,} bytes of HTML.")

        blocking_scripts = [
            script for script in soup.find_all("script", src=True)
            if not script.has_attr("async") and not script.has_attr("defer") and script.get("type", "").lower() != "module"
        ]
        if blocking_scripts:
            add_check(
                "performance", "warning", "Render-blocking scripts detected",
                f"Found {len(blocking_scripts)} external script(s) without async or defer: {_describe_elements(blocking_scripts)}.",
                "Consider async, defer, or module loading where execution order allows.",
            )
        else:
            add_check("performance", "pass", "No obvious render-blocking external scripts", "No external classic scripts without async or defer were found.")

        images_without_dimensions = [
            image for image in soup.find_all("img")
            if not image.get("width") or not image.get("height")
        ]
        if images_without_dimensions:
            add_check(
                "performance", "warning", "Images may cause layout shifts",
                f"Found {len(images_without_dimensions)} image(s) without both width and height: {_describe_elements(images_without_dimensions)}.",
                "Specify intrinsic image dimensions or an aspect ratio to reserve layout space.",
            )
        else:
            add_check("performance", "pass", "Image dimensions are declared", f"Checked {len(soup.find_all('img'))} image(s).")

        forms = len(soup.find_all("form"))
        buttons = len(soup.find_all("button"))
        links = len(soup.find_all("a"))
        inputs = len(soup.find_all("input"))

        return {
            "url": url,
            "final_url": response.url,
            "http_status": response.status_code,
            "forms": forms,
            "buttons": buttons,
            "links": links,
            "inputs": inputs,
            "seo": {"checks": checks["seo"]},
            "accessibility": {"checks": checks["accessibility"]},
            "performance": {
                "response_time_ms": response_time_ms,
                "html_size_bytes": response_bytes,
                "checks": checks["performance"],
            },
        }

    except Exception as e:
        return {"error": str(e)}


# -------------------------------------
# Generate Test Cases From Website
# -------------------------------------
def generate_website_test_cases(scan_result):

    try:

        prompt = f"""
You are a Senior QA Engineer.

Generate detailed QA test cases based on the following website information:

{scan_result}

Include:
- Positive test cases
- Negative test cases
- UI validation
- Functional validation
- Boundary scenarios

Format:

Test Case ID
Scenario
Steps
Expected Result
Priority
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        return response.text

    except Exception as e:
        return f"Error generating test cases: {str(e)}"


# -------------------------------------
# Generate Playwright Script
# -------------------------------------
def generate_playwright_from_website(url, scan_result):

    try:

        prompt = f"""
You are a Senior SDET.

Website URL:
{url}

Website Details:
{scan_result}

Generate a Playwright Python automation script.

Requirements:
- Use pytest
- Use Playwright sync API
- Include assertions
- Add comments
- Follow Page Object Model principles where possible

Return only Python code.
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        return response.text

    except Exception as e:
      error = str(e)

    if "RESOURCE_EXHAUSTED" in error:
        return """
⚠️ Gemini API quota exceeded.

Please wait a few minutes and try again.

If the issue continues:
• Use another Gemini project
• Or enable billing
"""

    if "UNAVAILABLE" in error:
        return """
⚠️ Gemini servers are currently busy.

Please try again after a minute.
"""

    return f"Error:\n{error}"