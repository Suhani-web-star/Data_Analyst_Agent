from bs4 import BeautifulSoup

def get_relevant_data(file_name: str, js_selector: str = None):
    with open(file_name, encoding="utf-8") as f:
        html = f.read()

    soup = BeautifulSoup(html, "html.parser")

    if js_selector:
        elements = soup.select(js_selector)
        return [el.get_text(strip=True) for el in elements]

    return [soup.get_text(strip=True)]
