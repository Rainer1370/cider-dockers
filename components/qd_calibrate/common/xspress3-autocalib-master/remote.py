#!/usr/bin/env python
import argparse
from flask import _app_ctx_stack 

import logging

# Borrowed from ActiveState
# http://code.activestate.com/recipes/439093-get-names-of-all-up-network-interfaces-linux-only/
import sys
import socket
import fcntl
import struct
import array
import os
import json
import re


config_root = '.'

if not os.path.exists(config_root+'/logs'):
    os.mkdir(config_root+'/logs')


logging.basicConfig(
    filename=config_root+'/logs/x3-autocalib.log',
    level=logging.DEBUG,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    stream=sys.stdout
)

std = logging.StreamHandler()
std.setLevel(logging.INFO)
logging.getLogger().addHandler(std)


wz = logging.getLogger('werkzeug')
wz.disabled = True

py = logging.getLogger('geventwebsocket.handler')
py.setLevel(logging.ERROR)


def all_interfaces():
    is_64bits = sys.maxsize > 2**32
    struct_size = 40 if is_64bits else 32
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    max_possible = 8 # initial value
    while True:
        bytes = max_possible * struct_size
        names = array.array('B', '\0' * bytes)
        outbytes = struct.unpack('iL', fcntl.ioctl(
            s.fileno(),
            0x8912,  # SIOCGIFCONF
            struct.pack('iL', bytes, names.buffer_info()[0])
        ))[0]
        if outbytes == bytes:
            max_possible *= 2
        else:
            break
    namestr = names.tostring()
    return [(namestr[i:i+16].split('\0', 1)[0],
             socket.inet_ntoa(namestr[i+20:i+24]))
            for i in range(0, outbytes, struct_size)]


def ip_regex_type(s, pat=re.compile(r'\d+\.\d+\.\d+\.\d+')):
    if not pat.match(s):
        raise argparse.ArgumentTypeError
    return s


if __name__ == '__main__':
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument('-b', '--bind', help='IP of interface to bind to', type=ip_regex_type, choices=[inf[1] for inf in all_interfaces()])
    parser.add_argument('-p', '--port', help='The port to bind to', default=5000, type=int, metavar='Port')
    #parser.add_argument('-i', '--baseip', help='The base IP of the Xspress system', default='192.168.0.1', type=ip_regex_type, metavar='IP')
    parser.add_argument('-i', '--baseip', help='The base IP of the Xspress system', default='10.0.1.1', type=ip_regex_type, metavar='IP')
    parser.add_argument('-s', '--save', action='store_true', help='Save command line arguments to config file')
    parser.add_argument('-c', '--carrier', action='store_true', help='Running on carrier card, dont setup-clocks')

    args = parser.parse_args()

    config = { 'ignore': [] }
    if os.path.exists(config_root+'/config.json'):
        with open(config_root+'/config.json') as cf:
            config = json.loads(cf.read())

    for k,v in vars(args).iteritems():
        if k == 'save':
            continue

        if not k in config:
            config[k] = v
        else:
            if v and parser.get_default(k) != v:
                config[k] = v


    if args.save:
        with open(config_root+'/config.json', 'w') as cf:
            cf.write(json.dumps(config, sort_keys=True, indent=4))



    if config['bind']:
        ip = config['bind']

    else:
        ip = None
        ifc = None

        # Lets not bind to localhost, x3 1g, or x3 10g, 
        base_sub = re.sub(r'(\d+\.\d+\.\d+\.)\d+', r'\1', config['baseip'])
        ignore_list = ['127.0.0.1']+[(base_sub+str(i)) for i in [1,2,3,4, 65,66,67,68]]+config['ignore']

        for inf in all_interfaces():
            if inf[1] in ignore_list:
                logging.info('Ignoring: {ifc}'.format(ifc=inf))
                continue

            if 'wlan' in inf[0]:
                logging.info('Ignoring WiFi: {ifc}'.format(ifc=inf))
                continue

            if 'virbr' in inf[0]:
                logging.info('Ignoring virbr: {ifc}'.format(ifc=inf))
                continue

            ip = inf[1]
            if ip is not None:
                ifc = inf
                break

        if ifc is not None:
            logging.info('Detected non xspress interface: {ifc}'.format(ifc=inf))
        else:
            logging.warning('Could not find a sane interface, using localhost')
            ip = '127.0.0.1'


    from modules import app, sockets
    from modules.xs import shutdown, start

    app.config['BASEIP'] = config['baseip']
    app.config['CARRIER'] = config['carrier']

    start()

    try:
       	from gevent import pywsgi
        from geventwebsocket.handler import WebSocketHandler

        logging.info('Running with websockets')
        logging.info(' * Running on http://{ip}:{port}/ (Press CTRL+C to quit)'.format(ip=ip, port=config['port']))

        server = pywsgi.WSGIServer((ip, config['port']), app, handler_class=WebSocketHandler, log=None)
        server.serve_forever()

    except ImportError:
        logging.warning('No websockets')
        app.run(host=ip, port=config['port'])

    finally:
        shutdown()
