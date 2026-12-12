# Spritmonitor API sample code

This repository contains sample code for the Spritmonitor API endpoints.
Individual API features have folders where you can find examples of usage.

* [Spritmonitor API documentation](https://api.spritmonitor.de/doc)

## Samples

| Folder | What it shows |
| --- | --- |
| [List_Vehicles](List_Vehicles) | The vehicles of the user, their tanks and their stored configuration |
| [List_Fuel_Entries](List_Fuel_Entries) | The fuel ups of a vehicle |
| [List_Expense_Entries](List_Expense_Entries) | The costs and notes of a vehicle |
| [List_General_Infos](List_General_Infos) | Fuel sorts, currencies, quantity units, cost types and the unit settings of the user |
| [List_Vehicle_Statistics](List_Vehicle_Statistics) | Consumption per month, cost distribution, expenses and refunds, driven distance and the consumption details of a tank - the data a custom dashboard is built from |
| [Add_Fuel_Entry](Add_Fuel_Entry) | Adding a fuel up, including the driving conditions it was made under |
| [Manage_Expense_Entries](Manage_Expense_Entries) | Adding, updating and deleting an expense, including recurring ones |
| [Manage_Reminders](Manage_Reminders) | Adding a reminder by date or odometer, updating it, marking it as done and deleting it |
| [List_Stations](List_Stations) | The user's gas stations and charging points, with the numeric country id that adding a fuel up expects |
| [Manage_Attachments](Manage_Attachments) | Uploading a receipt to an expense, listing, downloading and deleting it, and checking the attachment quota. Uploading needs a subscription, see the [profile settings](https://www.spritmonitor.de/en/my_account/profile.html) |

## Prerequisites

* User account on Spritmonitor ([Sign up here](https://www.spritmonitor.de/en/register.html))

## Using the code samples

In order to run the samples in this repository you will need to setup some environment variables. You can create a new access bearer token on the [Spritmonitor Password Page](https://www.spritmonitor.de/en/my_account/change_password.html). The app token can be requested on the [Spritmonitor App Token Request Page](https://www.spritmonitor.de/en/request_apptoken.html).


```bash
export BEARER_TOKEN='<your_bearer_token>'
export APP_TOKEN='<your_app_token>'
```

Be sure to replace  `<your_bearer_token>` with your own bearer token without the `< >`. The same applies for the app token.

## Python environment setup

You will need to have Python 3 installed to run this code samples. The Python samples use the `requests` package.

(Optionally) It is common and recommended not to install required packages globally, but locally under a project subfolder using `venv`.

```bash
python3 -m venv venv
source venv/bin/activate
```

You can install the package as follows:

```bash
pip install requests
```

## Error handling

Requests that add, update or delete an entry answer with HTTP status **200 even when the entry was
rejected**. The outcome is reported in the response body instead:

```json
{"errors": 1, "errormessages": {"quantity": {"isEmpty": "Value is required and can't be empty"}}}
```

`errors` is `0` when an update or delete went through, and when a reminder was added. Adding a
fuel up or an expense answers `{"id": 68820966}` on success instead, with the id of the new entry
and no `errors` field. A script that only looks at the HTTP status code will mistake a rejected
entry for a stored one, which is why every sample here passes its answer through
`check_for_errors()` before using it. Keep that check when you build on this code.

## Safe retries

A request that times out may still have stored the entry. Adding a fuel up, an expense or a
reminder accepts an optional `clientid`: 32 hexadecimal digits your script generates once per
entry (for example `uuid.uuid4().hex` in Python). Send the same `clientid` again when you retry,
and the entry is stored only once. [Add_Fuel_Entry](Add_Fuel_Entry) shows it.

## Support

* For general questions related to the Spritmonitor API, please contact the Spritmonitor support via the [Spritmonitor Contact Page](https://www.spritmonitor.de/en/contact.html).
* If there's an bug or issue with the sample code itself, please create a [new issue](https://github.com/FundF/Spritmonitor-API-sample-code/issues) here on GitHub.

## Contributing

We welcome pull requests that add meaningful additions to these code samples.

## Copyright

Copyright 2024 Fisch und Fischl GmbH

Licensed under the Apache License, Version 2.0: https://www.apache.org/licenses/LICENSE-2.0