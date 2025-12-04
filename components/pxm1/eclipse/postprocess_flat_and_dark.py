# This Python file uses the following encoding: utf-8

from time import sleep

import h5py
import numpy as np
from skimage.transform import resize


class PostProcessFlatAndDark:
    def __init__(self):
        pass

    def track_progress(self, progress):
        return

    def do_flat_dark_application(self, datafile, remove_outliers=True, use_gpu=True):
        # Initialize the progress bar
        progress = 0.0
        self.track_progress(progress)

        if datafile is None or datafile == "":
            print("No data file selected.")
            return False

        print("Reading files...")
        print("  Reading projection data")
        progress = 0.1
        self.track_progress(progress)
        try:
            with h5py.File(datafile, "r") as f:
                proj_shape = f["/exchange/data"].shape
                print(proj_shape)
        except:
            print(
                "   Errors reading data! I failed here. Please check the file and try again."
            )
            print("")
            progress = 1.0
            self.track_progress(progress)
            sleep(1)
            return False

        print("  Reading dark")
        progress = 0.1
        self.track_progress(progress)
        # try:
        with h5py.File(datafile, "r") as f:
            if f.get("/exchange/data_dark_raw").ndim == 3:
                f.get("/exchange/data_dark_raw").shape[0]
            else:
                pass
            darkStack = np.empty(f.get("/exchange/data_dark_raw").shape)
        with h5py.File(datafile, "r") as f:
            darkStack = np.asarray(f["/exchange/data_dark_raw"][...]).astype("float32")
        if np.ndim(darkStack) == 3:
            print(" Median filtering dark stack")
            dark = np.median(darkStack, axis=0)
            if dark.shape != proj_shape[-2:]:
                print(
                    "      WARNING: Dark image is of a different shape than dataset. Resizing dark..."
                )
                dark = resize(
                    dark, (proj_shape[-2], proj_shape[-1]), anti_aliasing=True
                )
                dark = np.asarray(dark, dtype=np.float32)
        else:
            dark = darkStack
        # except:
        #    print('  Error reading dark. Passing...')
        #    sleep(1)
        #    dark = None
        #    pass
        print("  Reading flat")
        progress = 0.5
        self.track_progress(progress)
        # try:
        with h5py.File(datafile, "r") as f:
            if f.get("/exchange/data_flat_raw").ndim == 3:
                number_of_flats = f.get("/exchange/data_flat_raw").shape[0]
            else:
                number_of_flats = 1
            flatStack = np.empty(f.get("/exchange/data_flat_raw").shape)
        with h5py.File(datafile, "r") as f:
            for z in range(number_of_flats):
                flatStack[z] = np.asarray(f.get("/exchange/data_flat_raw")[z])
                self.track_progress(0.5 + 0.2 * z / number_of_flats)
        if len(flatStack.shape) == 3:
            print("    Median filtering flat stack")
            flat = np.median(flatStack, axis=0)
            if flat.shape != proj_shape[-2:]:
                print(
                    "      WARNING: Reference image is of a different shape than dataset. Resizing reference..."
                )
                flat = resize(
                    flat, (proj_shape[-2], proj_shape[-1]), anti_aliasing=True
                )
                flat = np.asarray(flat, dtype=np.float32)
        else:
            flat = flatStack
        # except:
        #    print('      Error reading flat. Passing...')
        #    flat = None
        #    pass
        # imsave(os.path.join(os.path.dirname(datafile), 'median_flat.tif'),flat.astype("float32"))
        print("Opening file for writing")
        progress = 0.9
        self.track_progress(progress)

        # `with` calls f.__enter__ and f.__exit__ on the way in and out allowing the
        # file to close itself.
        with h5py.File(datafile, "r+") as f:
            for tag in ["data_flat", "data_dark"]:
                try:
                    del f["/exchange/{:s}".format(tag)]
                except KeyError:
                    pass  # Dataset doesn't exist so no need to delete

            progress = 0.95
            self.track_progress(progress)

            if flat is not None and np.all(np.isfinite(flat)):
                try:
                    f["/exchange/data_white"] = np.asarray(flat, dtype=np.float32)
                except:
                    print("  Error writing flat. Please check the ")
            else:
                print(
                    "  Error saving flat - bad data detected. No flat will be written."
                )

            progress = 0.98
            self.track_progress(progress)

            if dark is not None and np.all(np.isfinite(dark)):
                f["/exchange/data_dark"] = np.asarray(dark, dtype=np.float32)
            else:
                print(
                    "  Error saving dark - bad data detected. No dark will be written."
                )

            number_of_projections = np.asarray(f["/exchange/data"].shape[0])
            np.asarray(f["/exchange/data_flat_raw"].shape[0])
            np.asarray(f["/exchange/data_dark_raw"].shape[0])
            number_of_post_projections = np.asarray(
                f["/exchange/data_post_raw"].shape[0]
            )
            # split theta up into main and post and put into /exchange
            theta = f["/measurement/instrument/sample/setup/sample_theta"][...]
            f["/exchange/theta"] = theta[:number_of_projections]
            f["/exchange/theta_post"] = theta[
                number_of_projections : number_of_projections
                + number_of_post_projections
            ]

            try:
                detector_z = np.asarray(
                    f["/measurement/instrument/detector/setup/detector_z"]
                )
                if detector_z.ndim == 0 or len(detector_z) != number_of_projections:
                    if detector_z.ndim == 0:
                        detector_z = [float(detector_z)]
                    detector_z = np.ones(number_of_projections) * detector_z[0]
                    del f["/measurement/instrument/detector/setup/detector_z"]
                    f["/measurement/instrument/detector/setup/detector_z"] = detector_z
            except:
                detector_z = np.ones(number_of_projections)
                f["/measurement/instrument/detector/setup/detector_z"] = detector_z

            source_z = np.asarray(
                f["/measurement/instrument/source/setup/dage_source_z"]
            )
            try:
                del f["/measurement/instrument/source/setup/source_z"]
            except:
                print("No source Z available")
            f["/measurement/instrument/source/setup/source_z"] = source_z

            try:
                objective_magnification = np.asarray(
                    f["/measurement/instrument/detector/objective_magnification"]
                )
                if (
                    objective_magnification.ndim == 0
                    or len(objective_magnification) != number_of_projections
                ):
                    if objective_magnification.ndim == 0:
                        objective_magnification = [float(objective_magnification)]
                    objective_magnification = (
                        np.ones(number_of_projections) * objective_magnification[0]
                    )
                    del f["/measurement/instrument/detector/objective_magnification"]
                    f[
                        "/measurement/instrument/detector/objective_magnification"
                    ] = objective_magnification
            except:
                objective_magnification = np.ones(number_of_projections) * 20
                f[
                    "/measurement/instrument/detector/objective_magnification"
                ] = objective_magnification

            try:
                physical_pixel_size = np.asarray(
                    f["/measurement/instrument/detector/physical_pixel_size"]
                )
                if (
                    physical_pixel_size.ndim == 0
                    or len(physical_pixel_size) != number_of_projections
                ):
                    if physical_pixel_size.ndim == 0:
                        physical_pixel_size = [float(physical_pixel_size)]
                    physical_pixel_size = (
                        np.ones(number_of_projections) * physical_pixel_size[0]
                    )
                    del f["/measurement/instrument/detector/physical_pixel_size"]
                    f[
                        "/measurement/instrument/detector/physical_pixel_size"
                    ] = physical_pixel_size
            except:
                physical_pixel_size = np.ones(number_of_projections) * 13.5
                f[
                    "/measurement/instrument/detector/physical_pixel_size"
                ] = physical_pixel_size

            try:
                actual_pixel_size = np.asarray(
                    f["/measurement/instrument/detector/actual_pixel_size"]
                )
                if (
                    actual_pixel_size.ndim == 0
                    or len(actual_pixel_size) != number_of_projections
                ):
                    if actual_pixel_size.ndim == 0:
                        actual_pixel_size = [float(actual_pixel_size)]
                    actual_pixel_size = (
                        np.ones(number_of_projections) * actual_pixel_size[0]
                    )
                    del f["/measurement/instrument/detector/actual_pixel_size"]
                    f[
                        "/measurement/instrument/detector/actual_pixel_size"
                    ] = actual_pixel_size
            except:
                actual_pixel_size = np.ones(number_of_projections) * 0.065
                f[
                    "/measurement/instrument/detector/actual_pixel_size"
                ] = actual_pixel_size

        print("Process complete!")
        progress = 1.0
        self.track_progress(progress)
        return
