# coding=utf-8 
from flask import json, request, jsonify, send_file
import os

from modules import app, sockets

from modules.utils import InvalidRequest
from modules.xspressserver import XspressServer
from modules.datamodule import Xspress3Generation, DataModule, ScopeModule


from xspressscript import XspressConfiguration

import Queue
from threading import Lock

cmd_q = Queue.Queue()
reply_q = Queue.Queue()


# Shared data cache
cache = {}

# app.debug = True


server = XspressServer(cmd_q=cmd_q, reply_q=reply_q)
config = XspressConfiguration(cmd_q=cmd_q, reply_q=reply_q, server=server, cache=cache)
x3gen = Xspress3Generation()

config.set_generation(x3gen)

def started():
    x3gen.connect(config.get_cards(), baseip=app.config['BASEIP'])

server.set_get_cards(config.get_cards)
server.set_callback(started)
server.set_connected_callback(config.config)
server.set_wdchange_callback(config._restore)

def start():
    if not app.debug:
        server.setDaemon(True)
        server.set_baseip(app.config['BASEIP'])
        server.start()
        config.set_baseip(app.config['BASEIP'])
        config.set_carrier(app.config['CARRIER'])
        config.config()
        server.set_initial_config(True)

def shutdown():
    'closing xspress server and sockets'
    server.join()


def send_message(message):
    cmd_q.put(message+"\n")
    reply_q.put(message+"\n")
    config.check_save(message)

app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

# -----------------------------------------------------------------------------
# Read write server

# This requires gevent
@sockets.route('/api/server')
def socket(ws):
    import gevent

    def read():
        while not ws.closed:
            message = ws.receive()
            if message:
                if message == '__ping__':
                    ws.send('__pong__')
                else:
                    send_message(message)

    gevent.spawn(read)

    while not ws.closed:
        for _ in range(reply_q.qsize()):
            msg = reply_q.get_nowait()
            # print 'sending to ws', msg
            ws.send(msg)

        gevent.sleep(0.5)


# Long poll fall back
@app.route('/api/server/send', methods=['POST'])
def server_send():
    req = request.json['message']
    print 'req', req
    val = send_message(req)

    return jsonify({ 'response': 'cmd ok' }), 200

@app.route('/api/server/read')
def server_read():
    reply = ''
    for _ in range(reply_q.qsize()):
        reply += reply_q.get_nowait()
    # print reply

    return jsonify({ 'response': reply }), 200


@app.route('/api/server/start', methods=['GET'])
def server_start():
    server._start_xs()
    return jsonify({ 'response': 'cmd ok' }), 200

@app.route('/api/server/stop', methods=['GET'])
def server_stop():
    server._stop_xs()
    return jsonify({ 'response': 'cmd ok' }), 200

@app.route('/api/server/status', methods=['GET'])
def server_check():
    status = server._check_xs()
    network = server.connected()
    confg = server.configured()
    libx3 = server.libx3_init()

    try:
        from gevent import pywsgi
        from geventwebsocket.handler import WebSocketHandler
        gevent = True
    except:
        gevent = False


    return jsonify({ 
        'status': 1 if status else 0, 
        'network': 1 if network else 0,
        'configured': 1 if config else 0,
        'gevent': 1 if gevent else 0,
        'lx3': 1 if libx3 else 0,
        'cards': config.get_cards(),
     }), 200


@app.route('/api/server/gains', methods=['GET'])
def get_gains():
    gs = config.get_gains()
    gains = []
    for g in gs:
        gains.append({ 'gainid': g[0], '0': g[1], '1': g[2], 'gain': g[3], 'vpp': g[4], 'std': g[5], 'title': '{g} ({v}vpp)'.format(g=g[3], v=g[4]) })

    return json.dumps(gains), 200


@app.route('/api/server/gains/summary', methods=['GET'])
def gain_logs():
    reports = config.go_logs()
    return json.dumps(reports), 200


# -----------------------------------------------------------------------------

# Working dirs
@app.route('/api/server/wds', methods=['GET'])
def wds():
    return json.dumps(server.get_wds()), 200

@app.route('/api/server/wds/<name>', methods=['PUT'])
def change_wd(name):
    server.change_wd(name)
    return jsonify({ 'isSelected': True })

@app.route('/api/server/wds/<name>', methods=['POST'])
def create_wd(name):
    server.create_wd(name)
    return jsonify({ 'name': name })



# Current settings
@app.route('/api/server/setting', methods=['GET'])
def settings():
    confs = []
    cur = config.get_config()
    for k in config.available_set():
        confs.append({ 'name': k, 'value': cur[k] if k in cur else '' })

    return json.dumps(confs), 200

@app.route('/api/server/setting/<key>', methods=['PUT'])
def update_setting(key):
    req = request.get_json()
    if 'value' in req:
        if key in ['channels', 'first_ch', 'last_ch']:
            req['value'] = int(req['value'])

        execute = False
        if key in ['adc-gain', 'adc-offset']:
            execute = True
        config.add_conf(key, req['value'], execute=execute)

    return jsonify({ 'value': req['value'] }), 200


# Return Current Calibration
@app.route('/api/server/calibration/download')
def download_calibration():
    fn = config.download_config()
    if not fn:
        return 'Couldnt generate download', 500

    return send_file(fn['file'], mimetype='application/binary', as_attachment=True, attachment_filename='config-'+fn['name']), 200

@app.route('/api/server/calibration', methods=['GET'])
def calibration():
    confs = []
    cur = config.get_config()
    for k in config.available():
        confs.append({ 'type': k, 'raw': cur[k] if k in cur else '' })

    return json.dumps(confs), 200


@app.route('/api/server/calibration/<key>', methods=['PUT'])
def update_calibration(key):
    req = request.get_json()
    if 'raw' in req:
        config.add_conf(key, req['raw'])
        send_message(req['raw'])

    return jsonify({ 'raw': req['raw'] }), 200


# Dynamically register script methods
@app.route('/api/server/script', methods=['POST', 'GET'])
def run_script():
    script = request.args.get('script')
    if script is None:
        if  'script' in request.json:
            script = request.json['script']
        else:
            raise InvalidRequest('No script specified')

    if script in config.get_methods():
        getattr(config, script)(args=request.json)
        return jsonify({ "response" :script+': cmd ok' }), 200

    else:
        raise InvalidRequest('No such script')

@app.route('/api/server/playback')
def playbacks():
    return json.dumps(config.list_playback()), 200


@app.route('/api/server/playback/compress')
def compress():
    config.compress()

    return jsonify({ 'status': 'ok' }), 200

@app.route('/api/server/playback/download')
def download():
    file = request.args.get('file')
    if not file:
        return 'No file supplied', 401

    fn = config.download(file=request.args.get('file'))
    if not fn:
        return 'Couldnt generate download', 500

    return send_file(fn, mimetype='application/binary', as_attachment=True, attachment_filename=file), 200


@app.route('/api/server/playback/download_all')
def download_all():
    fn = config.download_all()
    if not fn:
        return 'Couldnt generate download', 500

    return send_file(fn, mimetype='application/binary', as_attachment=True, attachment_filename=fn), 200


@app.route('/api/server/reset_hist')
def reset_hist():
    if not 'reset-hist' in cache:
        return 'No reset histogram', 404

    return jsonify({ 'data': cache['reset-hist'], 'thresh': cache['reset-thresh'] }), 200


@app.route('/api/server/temps')
def temps():
    if not 'temps' in cache:
        return 'No temp history', 404

    return jsonify({ 'data': cache['temps'] }), 200


# -----------------------------------------------------------------------------
# Scope Mode
from scopetypes import ScopeTypes
scopetypes = ScopeTypes(x3gen)

@app.route('/api/generation')
def get_generation():
    return json.dumps(x3gen.get()), 200


@app.route('/api/mca')
def get_mca():
    return json.dumps(x3gen.hist()), 200

@app.route('/api/mca/save')
def save_mca():
    file = x3gen.hist_save(server.cwd(), config.conf('element', 'Fe55'), config.conf('bpkv', 100))
    return send_file(file, as_attachment=True)

@app.route('/api/mca/list')
def list_mcas():
    mcas = config.list_mcas()
    return json.dumps(mcas), 200


@app.route('/api/scope/configs')
def scope_configs():
    streamconfigs = []
    for k,v in scopetypes.configs().iteritems():
        streamconfigs.append({ 'config': k, 'settings': v })

    return json.dumps(streamconfigs), 200



@app.route('/api/scope/types')
def scope_options():
    stream = request.args.get('stream')
    st = scopetypes.streamtypes()
    if stream:
        if int(stream) in st:
            return jsonify({ 'stream': stream, 'types': st[int(stream)] }), 200
        else:
            raise InvalidRequest('Invalid stream specified')
    else:
        streamtypes = []
        for sid, types in st.iteritems():
            streamtypes.append({ 'stream': sid, 'types': types })

        return json.dumps(streamtypes), 200



@app.route('/api/scope/setup', methods=['POST'])
def setup_scope():
    if not 'stream' in request.json:
        raise InvalidRequest('No stream specified')
    # if not request.json['stream'].isdigit():
        # raise InvalidRequest('Invalid stream specified')


    if 'card' in request.json:
        card = int(request.json['card'])
    else:
        card = 0
        

    stream = int(request.json['stream'])
    if not stream >= 0 and stream <= 5:
        raise InvalidRequest('Invalid stream specified')

    if not 'channel' in request.json:
        raise InvalidRequest('No channel specified')
    # if not request.json['channel'].isdigit():
        # raise InvalidRequest('Invalid channel specified')

    channel = int(request.json['channel'])

    if not 'type' in request.json:
        raise InvalidRequest('No type specified')
    ty = request.json['type']

    if not ty in scopetypes.streamtypes()[stream]:
        raise InvalidRequest('Invalid type specified')

    path = 0
    card = -1

    if x3gen.get('generation') == 0:
        if stream == 0:
            send_message('xspress3 scope setup0 {path} {card} {channel} {type}'.format(path=path, card=card, channel=channel, type=ty))
        elif stream < 4:
            send_message('xspress3 scope setup123 {path} {card} {stream} {channel} {type}'.format(path=path, card=card, stream=stream, channel=channel, type=ty))
        else:
            send_message('xspress3 scope setup45 {path} {card} {stream} {channel} {type}'.format(path=path, card=card, stream=stream, channel=channel, type=ty))

    elif x3gen.get('generation') == 2:
        if stream < 5:
            send_message('xspress3 scope x3m-setup0-4 {path} {card} {stream} {channel} {type}'.format(path=path, card=card, stream=stream, channel=channel, type=ty))
        else:
            send_message('xspress3 scope x3m-setup5 {path} {card} {channel} {type}'.format(path=path, card=card, channel=channel, type=ty))

    elif x3gen.get('generation') == 3:
        if stream < 6:
            send_message('xspress3 scope v7-setup0-5 {path} {card} {stream} {channel} {type}'.format(path=path, card=card, stream=stream, channel=channel, type=ty))
        elif stream < 12:
            send_message('xspress3 scope v7-setup6-11 {path} {card} {stream} {channel} {type}'.format(path=path, card=card, stream=stream, channel=channel, type=ty))
        elif stream == 12:
            send_message('xspress3 scope v7-setup12 {path} {card} {channel} {type}'.format(path=path, card=card, channel=channel, type=ty))
        elif stream == 13:
            send_message('xspress3 scope v7-setup13 {path} {card} {channel} {type}'.format(path=path, card=card, channel=channel, type=ty))
        elif stream == 14:
            send_message('xspress3 scope v7-setup14 {path} {card} {type}'.format(path=path, card=card, type=ty))
        else:
            send_message('xspress3 scope v7-setup15 {path} {card} {type}'.format(path=path, card=card, type=ty))

    return json.dumps({ 'response': 'cmd ok' }), 200


@app.route('/api/scope/setstreams')
def scope_strs():
    strs = request.args.get('streams')
    if not strs:
        raise InvalidRequest('No stream count specified')

    config.add_conf('scope_streams', int(strs))
    send_message('xspress3 scope set-options 0 -1 set-streams {strs} sync'.format(strs=strs))

    return json.dumps({ 'response': 'cmd ok' }), 200



# Standard Data Modules
@app.route('/api/module/info')
def module_info():
    mod_name = request.args.get('module')
    if not mod_name:
        raise InvalidRequest('No module specified')

    mod = DataModule(module=mod_name)
    return jsonify(mod.get_details()), 200


@app.route('/api/module/data')
def module_data():
    mod_name = request.args.get('module')
    if not mod_name:
        raise InvalidRequest('No module specified')

    args = {}
    for k in ['t', 'start_y', 'end_y']:
        val = request.args.get(k)
        if val is not None:
            if val.isdigit():
                val = int(val)
            else:
                raise InvalidRequest(k+' is not an integer')
        args[k] = val

    mod = DataModule(module=mod_name)
    return json.dumps(mod.get_data(t=args['t'], start_y=args['start_y'], end_y=args['end_y'])), 200

@app.route('/api/module/list')
def module_list():
    files = os.listdir('/dev/shm')
    files = [e for e in files if not ('pulse-shm' in e)] 
    return json.dumps([ { 'module': m } for m in files ]), 200



# Scope Mode Module
@app.route('/api/scope/info')
def scope_info():
    mod = ScopeModule(module='xsp3_scope0')
    return jsonify(mod.get_details()), 200


@app.route('/api/scope/stream')
def scope_data():
    mod = ScopeModule(module='xsp3_scope0')

    start = request.args.get('start')
    if start:
        start = int(start)
    else:
        start = 0

    reset_thresh = request.args.get('reset_thresh')
    if reset_thresh:
        reset_thresh = int(reset_thresh)
    else:
        reset_thresh = None

    length = request.args.get('length')
    if length:
        length = int(length)
    else:
        length = 16384

    stream = request.args.get('stream')
    if stream is not None and stream.isdigit():
        save = False
        if request.args.get('save'):
            save = True

        ctmp = request.args.get('card')
        if ctmp is not None and ctmp.isdigit():
            card = ctmp
        else:
            card = 0


        return jsonify(mod.get_stream(int(card), int(stream), start=start, length=length, save=save, reset_thresh=reset_thresh)), 200
    else:
        return json.dumps(mod.get_streams(start=start, length=length, reset_thresh=reset_thresh, ncards=config.conf('cards', 1))), 200


@app.route('/api/scope/fft')
def scope_fft():
    mod = ScopeModule(module='xsp3_scope0')

    stmp = request.args.get('stream')
    if stmp is not None and stmp.isdigit():
        stream = stmp

        ctmp = request.args.get('card')
        if ctmp is not None and ctmp.isdigit():
            card = ctmp
        else:
            card = 0

        return jsonify(mod.get_fft(int(card), int(stream))), 200

    else:
        return jsonify(mod.get_ffts(ncards=config.conf('cards', 1))), 200


@app.route('/api/test')
def list_tests():
    return json.dumps(config.get_tests()), 200


@app.route('/api/test/<test>/<file>')
def get_test_file(test, file):
    cont = config.get_test_file(test, file)
    if cont:
        return json.dumps(cont), 200
    else:
        return json.dumps({ 'message': 'No such test file' }), 404


@app.route('/api/tests/download/<test>')
def download_test(test):
    fn = config.download_test(test)
    if not fn:
        return 'Couldnt generate download', 500

    return send_file(fn['file'], mimetype='application/binary', as_attachment=True, attachment_filename='test-'+test+'.tar.gz'), 200

