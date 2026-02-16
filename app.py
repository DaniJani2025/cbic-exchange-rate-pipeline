from flask import Flask
import logging
import warnings

warnings.filterwarnings('ignore')

app = Flask(__name__)

app.logger.setLevel(logging.WARNING)


from controller import salestrade_controller


@app.route('/')
def index():
    # app.logger.info('Processing request for /')
    return "Index"

# Run the app on a custom port
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=9000)
