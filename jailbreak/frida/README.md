```sh
# window 1
adb root
adb shell setenforce 0 # disable selinux for frida to work 👀
adb shell '/data/local/tmp/frida-server &'

# window 2
npm run watch

# window 3 (connects to USB device)
frida -U -l _agent.js -f com.pv.scr.pancardreader | tee dump.log
```
