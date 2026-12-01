"""
GStreamer Video Streaming with BlueROV Camera

This script demonstrates how to capture video frames from a BlueROV's camera using GStreamer, 
transform them into numpy arrays, and process them with OpenCV.
The script uses GStreamer to set up a video pipeline that retrieves the video stream from 
a specified IP address and port and processes it in real-time.
"""

import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
import numpy as np

# Class for handling the video stream
class Video:
    def __init__(self, ip_address, port=5600):
        """
        Initializes the Video class with the given UDP IP address and port.
        
        Args:
            ip_address (str): The IP address of the device streaming the video.
            port (int, optional): The UDP port for the video stream (default is 5600).
        """
        Gst.init(None)  # Initialize GStreamer
        self.ip_address = ip_address  # IP address of the video stream source
        self.port = port  # Port used for video streaming
        self.latest_frame = self._new_frame = None  # Initialize frame storage
        # Construct the GStreamer source pipeline with the provided IP and port
        self.video_source = 'udpsrc address={} port={}'.format(self.ip_address, self.port)  
        self.video_codec = '! application/x-rtp, payload=96 ! rtph264depay ! h264parse ! avdec_h264'
        self.video_decode = '! decodebin ! videoconvert ! video/x-raw,format=(string)BGR ! videoconvert'
        self.video_sink_conf = '! appsink emit-signals=true sync=false max-buffers=2 drop=true'
        self.video_pipe = None  # To store the GStreamer pipeline object
        self.video_sink = None  # To store the GStreamer sink object
        self.run()  # Start the video pipeline

    def start_gst(self, config=None):
        """
        Starts the GStreamer pipeline with the given configuration.
        
        Args:
            config (list, optional): A custom GStreamer configuration; if None, 
                                      it uses the default pipeline.
        """
        if not config:
            # Default configuration of the video pipeline
            config = [
                self.video_source,
                self.video_codec,
                self.video_decode,
                self.video_sink_conf
            ]
        command = ' '.join(config)  # Create the pipeline command from config
        self.video_pipe = Gst.parse_launch(command)  # Parse and launch the pipeline
        self.video_pipe.set_state(Gst.State.PLAYING)  # Set pipeline state to PLAYING
        self.video_sink = self.video_pipe.get_by_name('appsink0')  # Get the video sink (appsink)

    def gst_to_opencv(self, sample):
        """
        Converts a GStreamer sample (video frame) to a numpy array for OpenCV processing.
        
        Args:
            sample (Gst.Sample): A GStreamer sample containing the video frame.
        
        Returns:
            np.ndarray: The video frame as a numpy array in BGR format.
        """
        buf = sample.get_buffer()  # Get the buffer from the sample
        caps_structure = sample.get_caps().get_structure(0)  # Get the video caps (format)
        
        # Create a numpy array from the byte buffer, using the height and width from the caps
        array = np.ndarray(
            (
                caps_structure.get_value('height'),
                caps_structure.get_value('width'),
                3  # 3 channels for BGR color format
            ),
            buffer=buf.extract_dup(0, buf.get_size()), dtype=np.uint8
        ).copy()  # Make the array mutable
        return array

    def frame(self):
        """
        Retrieves the latest video frame.
        
        Returns:
            np.ndarray or None: The most recent frame, or None if no frame is available.
        """
        if self.frame_available():
            self.latest_frame = self._new_frame  # Update the latest frame
            self._new_frame = None  # Reset the new frame buffer
        return self.latest_frame

    def frame_available(self):
        """
        Checks if a new video frame is available.
        
        Returns:
            bool: True if a new frame is available, False otherwise.
        """
        return self._new_frame is not None

    def run(self):
        """
        Starts the video capture pipeline and listens for new video frames.
        """
        # Launch the pipeline with default configuration
        self.start_gst([
            self.video_source,
            self.video_codec,
            self.video_decode,
            self.video_sink_conf
        ])
        # Connect the callback function to the 'new-sample' signal from the video sink
        self.video_sink.connect('new-sample', self.callback)

    def callback(self, sink):
        """
        Callback function to process a new sample (video frame) from the video stream.
        
        Args:
            sink (Gst.Element): The GStreamer element that emitted the 'new-sample' signal.
        
        Returns:
            Gst.FlowReturn: Return value indicating success or failure of sample processing.
        """
        sample = sink.emit('pull-sample')  # Retrieve the sample (video frame) from the sink
        self._new_frame = self.gst_to_opencv(sample)  # Convert the sample to a numpy array
        return Gst.FlowReturn.OK  # Return success

