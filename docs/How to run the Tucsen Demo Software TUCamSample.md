# How to run the Tucsen Demo Software TUCamSample
TUCamSample is Tucsen's demo software. It's useful for debugging the tucsen SDK
and confirming the expected changes work with our cameras--without worrying about the
implementation details of our IOCs.

Note that you cannot run the tucsen IOC and TUCamSample at the same time.

To run TUCamSample:

1. In `selected_settings.sh`, add `START_TUCSEN_DEMO=true`
2. Update your terminal's environment variables: `source ~/.bashrc`
3. Restart the tucsen docker: `docker restart tucsen`

The following application should show up:

![TUCamSample.png](images/TUCamSample.png)

## Using TUCamSample
To acquire an image and save it to our local computer:

1. In Main Control, set your exposure time and click Ok
2. Set the Image save path to an existing folder in /data1
3. In Image Save, click Save (it will change to Stop Save)
4. In Main Control, click Live (you may have to click Stop first)

An image should be generated when the Stop Save button changes back to Save.

You can view the image counts by dragging the file into ImageJ.