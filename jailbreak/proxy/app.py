import sys
    
from flask import Flask, request
import requests

app = Flask(__name__)


def heading(request):
    print(f'\n--- {request.method} {request.path} ---')

def print_headers(headerful):
    print('Headers:')
    for k, v in headerful.headers.items():
        print(f'{k}: {v}')
    print()
 
def proxy(request):
    destination =  f"https://gateway.icloud.com/{request.full_path}"
    print(f"proxying {request.method} to", destination)
    req_data = request.get_data()

    headers = dict(request.headers)
    del headers["Host"]
    del headers["X-Forwarded-Host"]

    res = requests.request(request.method, destination, headers=headers, data=req_data)
    res_body, res_status_code = res.content, res.status_code
    print(f"---- response {res_status_code} ----")
    print_headers(res)
    print(res_body)

    return res_body, res_status_code
   
@app.route('/acsnservice/submit', methods=["POST"])
def acsnservice_submit():
    heading(request)
    print_headers(request)
    print(request.get_data().hex())

    return proxy(request)
    
@app.route('/', defaults={'path': ''}, methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'])
@app.route('/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'])
def catch_all(path):
    heading(request)
    print_headers(request)    
    print(request.get_data(as_text=True))

    # return '', 204
    return proxy(request)


if __name__ == '__main__':
    port = sys.argv[1]
    app.run(port=port or 24123)
