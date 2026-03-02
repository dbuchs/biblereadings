import os
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
import email.utils
from flask import Flask, Response, request
import requests

app = Flask(__name__)

# UTC-5 offset used as a stable reference timezone for daily index calculation
TIMEZONE_OFFSET_HOURS = 5

LONGBIBLEBOOKS = ['Genesis', 'Exodus', 'Leviticus', 'Numbers', 'Deuteronomy', 'Joshua', 'Judges', 'Ruth', '1Samuel', '2Samuel', '1Kings', '2Kings', '1Chronicles', '2Chronicles', 'Ezra', 'Nehemiah', 'Esther', 'Job', 'Psalms', 'Proverbs', 'Ecclesiastes', 'SongofSongs', 'Isaiah', 'Jeremiah', 'Lamentations', 'Ezekiel', 'Daniel', 'Hosea', 'Joel', 'Amos', 'Obadiah', 'Jonah', 'Micah', 'Nahum', 'Habakkuk', 'Zephaniah', 'Haggai', 'Zechariah', 'Malachi', 'Matthew', 'Mark', 'Luke', 'John', 'Acts', 'Romans', '1Corinthians', '2Corinthians', 'Galatians', 'Ephesians', 'Philippians', 'Colossians', '1Thessalonians', '2Thessalonians', '1Timothy', '2Timothy', 'Titus', 'Philemon', 'Hebrews', 'James', '1Peter', '2Peter', '1John', '2John', '3John', 'Jude', 'Revelation']
BIBLEBOOKS = ['GEN', 'EXO', 'LEV', 'NUM', 'DEU', 'JOS', 'JDG', 'RUT', '1SA', '2SA', '1KI', '2KI', '1CH', '2CH', 'EZR', 'NEH', 'EST', 'JOB', 'PSA', 'PRO', 'ECC', 'SNG', 'ISA', 'JER', 'LAM', 'EZK', 'DAN', 'HOS', 'JOL', 'AMO', 'OBA', 'JON', 'MIC', 'NAM', 'HAB', 'ZEP', 'HAG', 'ZEC', 'MAL', 'MAT', 'MRK', 'LUK', 'JHN', 'ACT', 'ROM', '1CO', '2CO', 'GAL', 'EPH', 'PHP', 'COL', '1TH', '2TH', '1TI', '2TI', 'TIT', 'PHM', 'HEB', 'JAS', '1PE', '2PE', '1JN', '2JN', '3JN', 'JUD', 'REV']
BIBLECHAPTERS = [50, 40, 27, 36, 34, 24, 21, 4, 31, 24, 22, 25, 29, 36, 10, 13, 10, 42, 150, 31, 12, 8, 66, 52, 5, 48, 12, 14, 3, 9, 1, 4, 7, 3, 3, 3, 2, 14, 4, 28, 16, 24, 21, 28, 16, 16, 13, 6, 6, 4, 4, 5, 3, 6, 4, 3, 1, 13, 5, 5, 3, 5, 1, 1, 1, 22]


def list_to_html_table(data):
    table = "<table>\n"
    for row in data:
        table += "<tr>"
        for item in row:
            table += "<td>{}</td>".format(item)
        table += "</tr>\n"
    table += "</table>"
    return table


@app.route("/")
def hello_http():
    request_json = request.get_json(silent=True)
    request_args = request.args

    if request_json and 'list' in request_json:
        request_code = request_json['list']
    elif request_args and 'list' in request_args:
        request_code = request_args['list']
    else:
        request_code = 'a010203040518a06070809101112131415161722a19a2021a232425a282930313233343536373839a4041424344a45464748495051525355545657a5859606162636465a262766'

    api_key = os.environ.get("DBT_API_KEY", "1ac4c54b-cc23-4a0d-980a-4938b1a47cac")

    books = {f"{i:02}": book for i, book in enumerate(BIBLEBOOKS, start=1)}
    books_reverse = {book: f"{i:02}" for i, book in enumerate(BIBLEBOOKS, start=1)}
    chapters = {book: chapters_count for book, chapters_count in zip(books.values(), BIBLECHAPTERS)}

    chapter_lists = list()
    request_parts = request_code.split("b")
    print(request_parts)
    request_lists = request_parts[0].split("a")
    for request_list in request_lists:
        request_books = [request_list[i:i+2] for i in range(0, len(request_list), 2)]
        chapter_list = list()
        for request_book in request_books:
            chapter_list.extend([[books[request_book], i] for i in range(1, chapters[books[request_book]]+1)])
        if len(chapter_list) > 0:
            chapter_lists.append(chapter_list)

    try:
        input_date = request_parts[1]
        input_datetime = datetime.strptime(input_date, '%Y%m%d')
    except Exception:
        input_datetime = datetime.strptime("20230401", '%Y%m%d')
    print(f"input date: {input_datetime}")

    try:
        printyn = request_parts[2]
    except Exception:
        printyn = "0"

    today_datetime = datetime.now() - timedelta(hours=TIMEZONE_OFFSET_HOURS)
    print(f"today_datetime: {today_datetime}")

    delta = today_datetime - input_datetime
    INDEX = delta.days
    print(f"INDEX: {INDEX}")

    if printyn == "1":
        output_table = []
        m = 0
        longbooks = dict(zip(BIBLEBOOKS, LONGBIBLEBOOKS))

        while m < 28:
            row = [(today_datetime + timedelta(days=m)).strftime('%B %d, %Y')]
            for b, chapter_list in enumerate(chapter_lists, start=1):
                book, chapter = chapter_list[(INDEX + m) % len(chapter_list)]
                row.append(longbooks[book] + " " + str(chapter))
            output_table.append(row)
            m += 1
        return Response(list_to_html_table(output_table), content_type='text/html')

    else:
        rss = ET.Element("rss")
        rss.set("version", "2.0")
        rss.set("xmlns:itunes", "http://www.itunes.com/dtds/podcast-1.0.dtd")
        channel = ET.SubElement(rss, "channel")
        ET.SubElement(channel, "title").text = "Bible Reading"
        ET.SubElement(channel, "description")
        ET.SubElement(channel, "link").text = "http://www.concordialcms.com"

        TIMESTAMP = today_datetime.strftime('%b %d %Y')

        for b, chapter_list in enumerate(chapter_lists, start=1):
            book, chapter = chapter_list[INDEX % len(chapter_list)]

            i = int(books_reverse[book])

            guid_string = f"{b:02} - {TIMESTAMP} {book} {chapter}"

            OTNT = "O" if i <= 39 else "N"
            url = f"https://4.dbt.io/api/bibles/filesets/ENGESV{OTNT}1DA/{book}/{str(chapter)}?v=4&key={api_key}"

            try:
                response = requests.get(url, headers={})
                response.raise_for_status()
                data = response.json()
            except requests.exceptions.RequestException as e:
                print("Error occurred:", e)
                return Response(f"Error fetching audio data: {e}", status=502)

            filename = data["data"][0]["path"]
            print(filename)

            item = ET.SubElement(channel, "item")
            ET.SubElement(item, "title").text = guid_string
            enclosure = ET.SubElement(item, "enclosure")
            enclosure.set("url", filename)
            enclosure.set("type", "audio/mpeg")
            enclosure.set("length", "60")

            guid = ET.SubElement(item, "guid")
            guid.text = guid_string
            guid.set("isPermaLink", "false")
            ET.SubElement(item, "pubDate").text = email.utils.format_datetime(today_datetime - timedelta(minutes=b))

    return Response(ET.tostring(rss, encoding='utf8').decode('utf8').replace('utf8', 'utf-8'), content_type='text/xml')


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
