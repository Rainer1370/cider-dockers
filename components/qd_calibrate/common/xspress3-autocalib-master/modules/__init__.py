import logging
logger = logging.getLogger(__name__)

from flask import Flask, jsonify
from flask_sockets import Sockets

app = Flask(__name__, static_folder='../static')
sockets = Sockets(app)

import modules.xs
from modules.utils import InvalidRequest
from modules.datamodule import ImgModException

@app.route('/')
def root():
    return app.send_static_file('index.html')
        

@app.errorhandler(InvalidRequest)
def handle_invalid_request(error):
    logger.info('Invalid Request: {e}'.format(e=error.to_dict()))
    response = jsonify(error.to_dict())
    return response, error.status_code

@app.errorhandler(ImgModException)
def handle_no_img(error):
    print error.to_dict()
    logger.info('ImgModException: Module Not Available')
    response = jsonify({ 'status_code': 404, 'message': [str(x) for x in error.args] })
    return response, 404


@app.errorhandler(Exception)
def handle_unexpected(error):
    logger.exception('Unhandled Exception: {e}'.format(e=error))
    response = jsonify({ 'status_code': 500, 'message': [str(x) for x in error.args] })
    return response, 500
