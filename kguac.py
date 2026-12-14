import requests
import hashlib
import argparse
import sys
import re
import ipaddress
import warnings
import json  # Import the json module for pretty printing
from requests.packages.urllib3.exceptions import InsecureRequestWarning
import shutil
import math
import time

version = "1.0.8"

# Variables for storing input parameters
ucm_ip = ""
ucm_port = ""
username = ""
password = ""
api_version = ""
loading_time = 0.01 # Time delay for the loading effect

def is_valid_ip(ip):
    # Regular expression pattern for valid IPv4 addresses
    ip_pattern = re.compile(r"^(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$")
    return bool(ip_pattern.match(ip))  # Return True if valid, False otherwise

def is_valid_subnet_mask(subnet_mask):
    try:
        # Parse the subnet mask
        subnet = ipaddress.IPv4Network(f"0.0.0.0/{subnet_mask}", strict=False)
        return not subnet.with_prefixlen.endswith('/0')
    except ValueError:
        return False

ERROR_RETURN_CODES = {
    0	: "Success",
    -1	: "Invalid parameters",
    -5	: "Need authentication",
    -6	: "Cookie error",
    -7	: "Connection closed",
    -8	: "System timeout",
    -9	: "Abnormal system error!",
    -15	: "Invalid value",
    -16	: "No such item. Please refresh the page and try again",
    -19	: "Unsupported",
    -24	: "Failed to operate data",
    -25	: "Failed to update data",
    -26	: "Failed to get data",
    -37	: "Wrong account or password!",
    -43	: "Some data in this page has been modified or deleted. Please refresh the page and try again",
    -44	: "This item has been added",
    -45	: "Operating too frequently or other users are doing the same operation. Please retry after 15 seconds.",
    -46	: "Operating too frequently or other users are doing the same operation. Please retry after 15 seconds.",
    -47	: "No permission",
    -50	: "Command contains sensitive characters",
    -51	: "Another task is running now",
    -57	: "Operating too frequently, or other users are doing the same operation. Please retry after 60 seconds",
    -68	: "Login Restriction",
    -69	: "There is currently a conference going on. Changes cannot be applied at this time",
    -70	: "Login Forbidden",
    -71	: "The username doesn't exist",
    -90	: "The conference is busy, cannot be edited or deleted",
    -98	: "There are currently digital calls. Failed to apply configuration",
}

parser = argparse.ArgumentParser(description="Grandstream UCM Api Client")
parser.add_argument("-v", action="store_true", help="Print version info")
parser.add_argument("-e", help="ERROR RETURN CODES Meaning")
parser.add_argument("-I", help="UCM IP Address")
parser.add_argument("-P", help="UCM Port Number")
parser.add_argument("-u", help="API Username")
parser.add_argument("-p", help="API User Password")
parser.add_argument("-V", help="API Version")
parser.add_argument("-A", "--authentication", action="store_true", help="Enable verbose mode for Authentication")

args = parser.parse_args()

if args.v:
    print("\nkguac version: {}".format(version))
    sys.exit(0)

if args.e:
    print(args.e, ERROR_RETURN_CODES[int(args.e)])
    sys.exit(0)

if args.I:
    if is_valid_ip(args.I):
        if not is_valid_subnet_mask(args.I):
            ucm_ip = args.I

if args.u:
    username = args.u

if args.p:
    password = args.p

if args.P:
    ucm_port = args.P

if args.V:
    if args.V == "1.0" or args.V == "1.1":
        api_version = args.V

# Verbose flag
LOG_AUTH_MODE = args.authentication

# Function to display a progress bar
def progress_bar(progress, total):
    percent = 100 * (progress / float(total))
    terminal_width, _ = shutil.get_terminal_size()
    if terminal_width > 80:
        terminal_width = 80

    bar_width = int((terminal_width - 10) * (percent / 100))
    bar = '>' * bar_width + ' ' * (terminal_width - 10 - bar_width)

    print(f"\r[{bar}] {percent:.2f}%", end="\r")

# ASCII logo used in the script
logo = [
    "                   ",
    "   ┬┌─┌─┐┬ ┬┌─┐┌─┐ ",
    "   ├┴┐│ ┬│ │├─┤│   ",
    "   ┴ ┴└─┘└─┘┴ ┴└─┘ ",
    "====================="
]

tmplr = [
    "",
    "   ┓┏┓┏┓┳┳┏┓┏┓ ",
    "   ┃┫ ┃┓┃┃┣┫┃  ",
    "   ┛┗┛┗┛┗┛┛┗┗┛ ",
    ""
]

# Function to display the loading logo
def slow_print_logo(logo, delay):
    for line in logo:
        print(line)
        time.sleep(delay)  # Add delay between each line

def logo_loading():
    slow_print_logo(tmplr, delay=loading_time+0.01)  # Adjust delay for slower/faster printing

# Function to clear the terminal screen
def clear():
    os.system('cls' if os.name == 'nt' else 'clear')  # Clear screen for Windows ('cls') or Unix/Linux ('clear')

# Main function for running the loading effect
def loading():
    #clear()  # Clear the terminal screen
    logo_loading()  # Show the ASCII logo with a loading effect

def log_authentication(message):
    """Print verbose messages if verbose mode is enabled."""
    if LOG_AUTH_MODE:
        # print(f"""[VERBOSE:
# {message}
# ] """)
        print(message)

# Suppress InsecureRequestWarning from urllib3
warnings.simplefilter('ignore', InsecureRequestWarning)

def get_challenge_response(ucm_ip, ucm_port, username, password, api_version):
    url = f"https://{ucm_ip}:{ucm_port}/api"
    payload = {
        "request": {
            "action": "challenge",
            "user": username,
            "version": api_version
        }
    }
    headers = {
        "Content-Type": "application/json;charset=UTF-8",
        "Connection": "close"
    }

    if args.authentication:
        print()
    log_authentication(">>>>>>>>>>> [Challenge Request Send]")
    log_authentication(payload)
    response = requests.post(url, json=payload, headers=headers, verify=False)
    if args.authentication:
        print()

    if response.status_code == 200:
        log_authentication("<<<<<<<<<<< [Server Response]:{Challenge Received}")
        status = response.json().get("status", {})
        status_temp = str(status) + " " + str(ERROR_RETURN_CODES[int(status)])
        log_authentication(status_temp)
        log_authentication(json.dumps(response.json(), indent=4))
        challenge = response.json().get("response", {}).get("challenge")
        if challenge:
            md5_hash = hashlib.md5((challenge + password).encode()).hexdigest()
            return md5_hash
        else:
            raise ValueError("Challenge not received from server")
            print(response.text)
    else:
        raise ValueError(f"Error fetching challenge: {response.status_code} - {response.text}")
        print(response.text)

def login_with_token(ucm_ip, ucm_port, username, token):
    url = f"https://{ucm_ip}:{ucm_port}/api"
    payload = {
        "request": {
            "action": "login",
            "token": token,
            "user": username
        }
    }
    headers = {
        "Content-Type": "application/json;charset=UTF-8",
        "Connection": "close"
    }

    if args.authentication:
        print()
    log_authentication(">>>>>>>>>>> [Login Request Send]")
    log_authentication(payload)
    if args.authentication:
        print()
    response = requests.post(url, json=payload, headers=headers, verify=False)
    if response.status_code == 200:
        log_authentication("<<<<<<<<<<< [Server Response]:{Cookie Received}")
        status = response.json().get("status", {})
        status_temp = str(status) + " " + str(ERROR_RETURN_CODES[int(status)])
        log_authentication(status_temp)
        log_authentication(json.dumps(response.json(), indent=4))
        cookie = response.json().get("response", {}).get("cookie")
        if cookie:
            return cookie
        else:
            raise ValueError("Cookie not received from server")
            print(response.text)
    else:   
        raise ValueError(f"Error fetching cookie: {response.status_code} - {response.text}")
        print(response.text)

def perform_action(ucm_ip, ucm_port, cookie, action, options=None):
    url = f"https://{ucm_ip}:{ucm_port}/api"
    payload = {
        "request": {
            "action": action,
            "cookie": cookie
        }
    }

    # Add any additional options provided by the user
    if options:
        payload["request"].update(options)

    headers = {
        "Content-Type": "application/json;charset=UTF-8",
        "Connection": "close"
    }
    print(">>>>>>>>>>> [Request Send]")
    print(payload)
    print()
    print("<<<<<<<<<<< [Server Response]")
    response = requests.post(url, json=payload, headers=headers, verify=False)
    if response.status_code == 200:
        try:
            status = response.json().get("status", {})
            print(status, ERROR_RETURN_CODES[int(status)])
        except:
            print("NO Status Code")
        return response.json()
    else:
        raise ValueError(f"Error performing action '{action}': {response.status_code} - {response.text}")

def additional_actions(ucm_ip, ucm_port, cookie):
    while True:
        action = input("\nEnter an action (e.g., 'getSystemStatus') or type 'exit' to quit: ").strip()
        if action.lower() == "exit":
            print("Exiting the script.")
            break
        if action.lower() == "quit":
            print("Exiting the script.")
            break

        options = {}

        # Check if specific mandatory options are needed
        if action.lower() == "cdrapi":
            format_option = input("Enter format (e.g., 'json' or 'xml' or 'csv'): ").strip()
            options["format"] = format_option
        if action.lower() == "pmsapi":
            format_option = input("Enter format (e.g., 'json' or 'xml' or 'csv'): ").strip()
            options["format"] = format_option

        # Ask user for additional options
        add_option = input("Do you want to add more options? (yes/no): ").strip().lower()
        while add_option == "yes":
            key = input("Enter option key (e.g., 'startTime'): ").strip()
            value = input("Enter option value (e.g., '2024-09-01T00:00'): ").strip()
            options[key] = value
            add_option = input("Do you want to add another option? (yes/no): ").strip().lower()

        print()
        try:
            result = perform_action(ucm_ip, ucm_port, cookie, action, options)
            # Pretty-print the JSON response
            print(f"{action.lower()}:")
            print(json.dumps(result, indent=4))
        except Exception as e:
            print(f"Error: {str(e)}")

def main(ucm_ip, ucm_port, username, password, api_version):
    # Prompt for user input if not provided via arguments
    loading()
    total_steps = 100

    if api_version == "":
        while True:
            api_version = input("Enter API Version > ")
            try:
                if api_version == "1.0" or api_version == "1.1":
                    break
            except:
                continue
    if ucm_ip == "":
        while True:
            ucm_ip = input("Enter the UCM IP address > ")
            if is_valid_ip(ucm_ip):
                if is_valid_subnet_mask(ucm_ip):
                    print("Entered value is Subnet Mask not IP Addresss")
                    continue
                else:
                    break
            else:
                print("Invalid IP address. Please enter a valid IPv4 address.")
    if not ucm_port:
        ucm_port = input("Enter SIP server port (e.g., 8089) > ").strip() or "8089"
    if not username:
        username = input("Enter API username > ").strip()
    if not password:
        password = input("Enter API password > ").strip()

    try:
        # Fetch challenge response and login
        token = get_challenge_response(ucm_ip, ucm_port, username, password, api_version)
        cookie = login_with_token(ucm_ip, ucm_port, username, token)
        print()
        print("Login Successful!!! Cookie:", cookie)
        print()

        # Get initial system status
        system_status = perform_action(ucm_ip, ucm_port, cookie, "getSystemStatus")
        # Pretty-print the JSON response for system status
        print("System Status:")
        print(json.dumps(system_status, indent=4))

        # Prompt for additional actions
        additional_actions(ucm_ip, ucm_port, cookie)

    except Exception as e:
        print(f"Error: {str(e)}")

try:
    if __name__ == "__main__":
        main(ucm_ip, ucm_port, username, password, api_version)
except:
    print("\nkguac Stop Executing.")

finally:
    print("\n[kguac_v{}]:".format(version))