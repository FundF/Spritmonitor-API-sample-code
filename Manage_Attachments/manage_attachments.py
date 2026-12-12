"""
Attachments: receipts and other documents on fuel ups and expenses.

Uploading needs an active subscription - the attachment subscription of the Spritmonitor app for
iOS or Android, or a Silver or Gold supporter subscription on the website, offered in the profile
settings: https://www.spritmonitor.de/en/my_account/profile.html
Downloading and deleting work without one. get_attachment_quota() tells whether an upload will be
accepted.
"""
import requests
import os
import sys
import json
import uuid
import hashlib
import datetime

SM_API_URL = "https://api.spritmonitor.de/v1"

# To set your enviornment variables in your terminal run the following line:
# export 'BEARER_TOKEN'='<your_bearer_token>'
# export 'APP_TOKEN'='<your_app_token>'
bearer_token = os.environ.get("BEARER_TOKEN")
app_token = os.environ.get("APP_TOKEN")

# A minimal one-page PDF, used when no file is given on the command line
SAMPLE_PDF = (b"%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj "
              b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
              b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 100]>>endobj\n"
              b"trailer<</Root 1 0 R>>\n%%EOF\n")

def bearer_auth(r):
    """
    Set authorization header
    """

    r.headers["Authorization"] = f"Bearer {bearer_token}"
    r.headers["Application-ID"] = app_token
    r.headers["User-Agent"] = "Python Spritmonitor API Access Example"
    return r

def connect_to_sm_rest(url, method="GET", params=None, files=None):
    """
    Send request to Spritmonitor REST endpoint and return the raw response
    """
    response = requests.request(method, url, params=params, files=files, auth=bearer_auth)
    if response.status_code != 200:
        raise Exception(
            "Request returned an error: {} {}".format(
                response.status_code, response.text
            )
        )
    return response

def check_for_errors(result):
    """
    Spritmonitor answers with HTTP status 200 even when a request was rejected. The outcome is in
    the response body: a rejected request answers with "errors", the number of problems, and
    "errormessages" describing them. Always check the body as well as the status code.
    """
    if isinstance(result, dict) and result.get("errors"):
        raise Exception(
            "Request was rejected: {}".format(json.dumps(result.get("errormessages", {})))
        )
    return result

def get_attachment_quota():
    """
    Whether the user can upload attachments, and how many more fit:
    {"subscription": true, "used": 37, "limit": 100, "free": 63}

    Uploading needs a subscription - the attachment subscription of the Spritmonitor app for iOS
    or Android, or a Silver or Gold supporter subscription on the website, offered in the
    profile settings: https://www.spritmonitor.de/en/my_account/profile.html
    """
    return connect_to_sm_rest(f"{SM_API_URL}/attachmentquota.json").json()

def upload_attachment(vehicle, entry_kind, entry, filename, content):
    """
    vehicle     Numeric Spritmonitor ID of the vehicle the entry belongs to
    entry_kind  "fueling" or "costnote"
    entry       Numeric ID of the fuel up or expense to attach the file to
    filename    File name; its extension decides the type: .jpg, .jpeg, .png or .pdf
    content     The file's bytes, at most 2 MB

    One file per request, at most 2 per entry. Needs a subscription with free places, see
    get_attachment_quota(). Returns the id of the stored attachment.
    """

    if vehicle == 0:
        raise Exception("Invalid vehicle ID")

    url = f"{SM_API_URL}/vehicle/{vehicle}/{entry_kind}/{entry}/attachment.json"
    # Uploads are the one write that needs POST, as multipart/form-data in the field attachments[]
    result = check_for_errors(connect_to_sm_rest(url, "POST", files={"attachments[]": (filename, content)}).json())

    # The server answers with the MD5 checksum of what arrived - compare it with what was sent
    if result.get("md5") != hashlib.md5(content).hexdigest():
        raise Exception("Upload arrived damaged: checksums do not match")
    return result["id"]

def list_expense_attachments(vehicle, costnote):
    """
    The attachments of an expense, from its "attachments" field in costsnotes.json:
    [{"id": "1026657", "filename": "receipt.pdf", "type": "PDF"}]. Fuel ups list theirs the same
    way in fuelings.json. The field is missing when an entry has no attachments.
    """
    url = f"{SM_API_URL}/vehicle/{vehicle}/costsnotes.json"
    for entry in connect_to_sm_rest(url).json():
        if str(entry["id"]) == str(costnote):
            return entry.get("attachments", [])
    return []

def download_attachment(attachment):
    """
    Returns the file's name and bytes. Downloading works without a subscription.
    """
    response = connect_to_sm_rest(f"{SM_API_URL}/attachment/{attachment}")
    # A refused download answers with JSON errors instead of the file
    if response.headers.get("Content-Type", "").startswith("application/json"):
        check_for_errors(response.json())
    filename = response.headers.get("Content-Disposition", "").partition('filename="')[2].rstrip('"')
    return filename, response.content

def delete_attachment(attachment):
    """
    Delete an attachment. This cannot be undone. It frees its place in the quota.
    """
    return check_for_errors(connect_to_sm_rest(f"{SM_API_URL}/attachment/{attachment}.delete").json())

def main():
    vehicle_Id = 0  # set vehicle ID!

    # The file to attach: given on the command line, or a small sample PDF
    if len(sys.argv) > 1:
        filename = os.path.basename(sys.argv[1])
        with open(sys.argv[1], "rb") as f:
            content = f.read()
    else:
        filename, content = "receipt.pdf", SAMPLE_PDF

    quota = get_attachment_quota()
    print(f"Attachments: {quota['used']} used, {quota['free']} free")
    if not quota["subscription"] or quota["free"] == 0:
        print("No room for an attachment - uploading needs a subscription with free places")
        return

    # A sample expense to attach the file to, so that this sample leaves your data as it was
    url = f"{SM_API_URL}/vehicle/{vehicle_Id}/costnote.json"
    params = {"date": datetime.date.today().strftime("%d.%m.%Y"), "costtype": 7, "price": 89.4,
              "currencyid": 0, "odometer": 123456, "clientid": uuid.uuid4().hex,
              "note": "Sample entry created by the Spritmonitor API sample code"}
    costnote_Id = check_for_errors(connect_to_sm_rest(url, params=params).json())["id"]
    print(f"Expense entry {costnote_Id} added")

    try:
        attachment_Id = upload_attachment(vehicle_Id, "costnote", costnote_Id, filename, content)
        print(f"Attachment {attachment_Id} uploaded")

        for attachment in list_expense_attachments(vehicle_Id, costnote_Id):
            print(f"Listed: {attachment['id']} {attachment['filename']} ({attachment['type']})")

        name, data = download_attachment(attachment_Id)
        print(f"Downloaded {name}, {len(data)} bytes, {'identical' if data == content else 'DIFFERENT'}")

        delete_attachment(attachment_Id)
        print("Attachment deleted")
    finally:
        # remove the sample expense again, also when a step above failed. Deleting an expense
        # deletes its attachments with it.
        check_for_errors(connect_to_sm_rest(f"{SM_API_URL}/vehicle/{vehicle_Id}/costnote/{costnote_Id}.delete").json())
        print("Expense entry deleted")

if __name__ == "__main__":
    main()
