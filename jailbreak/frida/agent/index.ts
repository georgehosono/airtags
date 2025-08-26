const resume = ObjC.classes.__NSCFLocalSessionTask["- resume"];
const setHTTPBody = ObjC.classes.NSMutableURLRequest["- setHTTPBody:"];
// const setURL = ObjC.classes.NSMutableURLRequest["- setURL:"];
const requestWithURL = ObjC.classes.NSMutableURLRequest["+ requestWithURL:"];

Interceptor.attach(resume.implementation, {
  onEnter(args) {
    const task = new ObjC.Object(args[0]);
    const req = task.originalRequest ? task.originalRequest() : null;

    if (!req) { console.log("fail"); return; }

    const method = req.HTTPMethod().toString();
    const url = req.URL().absoluteString().toString();

    console.log("[request]", `[${new Date()}] ${method} ${url}`);

    const headers = req.allHTTPHeaderFields();
    console.log("[request]", headers.toString());

    const body = req.HTTPBody();
    const bodyString = ObjC.classes.NSString.alloc().initWithData_encoding_(
      body,
      4,
    );
    
    console.log("[request]", bodyString.toString());
    
    const bodyBytes = body?.bytes()?.readByteArray(body?.length());
    console.log("[request]", hexdump(bodyBytes, { offset: 0, length: body?.length(), header: true, ansi: false }));
  },
});

Interceptor.attach(setHTTPBody.implementation, {
  onEnter(args) {
      const request = new ObjC.Object(args[0]);
    const ogNSURL = request.URL();
    const og = ogNSURL.absoluteString().toString();

    console.log("look:", og);

    if (og.includes("gateway.icloud.com")) {
        const mod = og.replace("gateway.icloud.com", "gateway.wario.shr.cx");
        const newUrl = ObjC.classes.NSURL.URLWithString_(mod);
        request.setURL_(newUrl);
        console.log("replaced!");
    }

    
    if (og.includes("fmipalservice.icloud.com")) {
        const mod = og.replace("fmipalservice.icloud.com", "fmipalservice.wario.shr.cx");
        const newUrl = ObjC.classes.NSURL.URLWithString_(mod);
        request.setURL_(newUrl);
        console.log("replaced!");
    }  }
});
/*
Interceptor.attach(setHTTPBody.implementation, {
  onEnter(args) {
    console.log(`-[NSMutableURLRequest setHTTPBody:${args[2]}]`);
    const body = new ObjC.Object(args[2]);
    const bodyString = ObjC.classes.NSString.alloc().initWithData_encoding_(
      body,
      4,
    );

    const url = new ObjC.Object(args[0]).URL();
    const urlString = url ? url.absoluteString().toString() : "no url";

    console.log(urlString);
    console.log(bodyString.toString());

    if (urlString != "https://gateway.icloud.com/acsnservice/fetch") {
    }
  },
});
*/
