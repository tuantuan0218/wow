// hidinject.c — virtual HID keyboard+mouse via IOHIDUserDevice (dlopen, no SDK headers needed)
// build: clang -framework CoreFoundation -o hidinject hidinject.c
// run:   sudo ./hidinject key 0x29   (Esc)  |  sudo ./hidinject click  |  sudo ./hidinject test
#include <CoreFoundation/CoreFoundation.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef void* IOHIDUserDeviceRef;
typedef long IOReturn;

static IOHIDUserDeviceRef (*_create)(void*, void*);
static IOReturn (*_report)(IOHIDUserDeviceRef, uint8_t*, long);

static const unsigned char kb_desc[] = {
0x05,0x01,0x09,0x06,0xA1,0x01,0x05,0x07,0x19,0xE0,0x29,0xE7,0x15,0x00,0x25,0x01,
0x75,0x01,0x95,0x08,0x81,0x02,0x95,0x01,0x75,0x08,0x81,0x01,0x95,0x06,0x75,0x08,
0x15,0x00,0x25,0x65,0x05,0x07,0x19,0x00,0x29,0x65,0x81,0x00,0xC0};

static const unsigned char ms_desc[] = {
0x05,0x01,0x09,0x02,0xA1,0x01,0x09,0x01,0xA1,0x00,0x05,0x09,0x19,0x01,0x29,0x03,
0x15,0x00,0x25,0x01,0x75,0x01,0x95,0x03,0x81,0x02,0x95,0x01,0x75,0x05,0x81,0x01,
0x05,0x01,0x09,0x30,0x09,0x31,0x15,0x81,0x25,0x7F,0x75,0x08,0x95,0x02,0x81,0x06,
0xC0,0xC0};

static IOHIDUserDeviceRef make_dev(const unsigned char*desc, int dlen, const char*name){
    CFDataRef rd = CFDataCreate(NULL, desc, dlen);
    CFStringRef prod = CFStringCreateWithCString(NULL, name, kCFStringEncodingUTF8);
    const void* keys[] = { CFSTR("ReportDescriptor"), CFSTR("Product") };
    const void* vals[] = { rd, prod };
    CFDictionaryRef props = CFDictionaryCreate(NULL, keys, vals, 2,
        &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    IOHIDUserDeviceRef d = _create(NULL, props);
    CFRelease(rd); CFRelease(prod); CFRelease(props);
    return d;
}

static void kb_report(IOHIDUserDeviceRef d, unsigned char key, unsigned char mod){
    unsigned char r[8] = {mod,0,key,0,0,0,0,0};
    _report(d, r, 8);
    usleep(40000);
    unsigned char r0[8] = {0,0,0,0,0,0,0,0};
    _report(d, r0, 8);
    usleep(20000);
}

static void ms_report(IOHIDUserDeviceRef d, unsigned char btn, signed char dx, signed char dy){
    unsigned char r[3] = {btn, (unsigned char)dx, (unsigned char)dy};
    _report(d, r, 3);
}

int main(int argc, char**argv){
    void *io = dlopen("/System/Library/Frameworks/IOKit.framework/IOKit", RTLD_NOW);
    if(!io){ printf("dlopen fail: %s\n", dlerror()); return 1; }
    _create = dlsym(io, "IOHIDUserDeviceCreate");
    _report = dlsym(io, "IOHIDUserDeviceHandleReport");
    if(!_create || !_report){ printf("dlsym fail create=%p report=%p\n", (void*)_create, (void*)_report); return 1; }
    IOHIDUserDeviceRef kb = make_dev(kb_desc, sizeof(kb_desc), "PiKbd");
    IOHIDUserDeviceRef ms = make_dev(ms_desc, sizeof(ms_desc), "PiMouse");
    if(!kb || !ms){ printf("dev create fail kb=%p ms=%p\n", kb, ms); return 1; }
    printf("OK devices kb=%p ms=%p\n", kb, ms); fflush(stdout);
    if(argc < 2){ sleep(1); return 0; }
    if(!strcmp(argv[1],"key") && argc>=3){
        int k = (int)strtol(argv[2],0,0);
        unsigned char mod = (argc>=4)?(unsigned char)strtol(argv[3],0,0):0;
        kb_report(kb, (unsigned char)k, mod);
        printf("key 0x%02x sent\n", k);
    } else if(!strcmp(argv[1],"keys") && argc>=3){
        for(int i=2;i<argc;i++){
            int k=(int)strtol(argv[i],0,0);
            kb_report(kb,(unsigned char)k,0);
            usleep(150000);
        }
        printf("keys sent\n");
    } else if(!strcmp(argv[1],"click")){
        ms_report(ms, 1, 0, 0); usleep(70000); ms_report(ms, 0, 0, 0);
        printf("click sent\n");
    } else if(!strcmp(argv[1],"move") && argc>=4){
        int dx=atoi(argv[2]), dy=atoi(argv[3]);
        int steps = 8;
        for(int i=0;i<steps;i++){
            ms_report(ms, 0, (signed char)(dx/steps), (signed char)(dy/steps));
            usleep(15000);
        }
        printf("moved %d,%d\n", dx, dy);
    } else if(!strcmp(argv[1],"test")){
        ms_report(ms, 1, 0, 0); usleep(60000); ms_report(ms, 0, 0, 0);
        usleep(200000);
        kb_report(kb, 0x2C, 0);
        printf("test click+space sent\n");
    }
    sleep(1);
    return 0;
}
