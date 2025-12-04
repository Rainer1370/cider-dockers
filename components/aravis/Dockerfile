ARG REMOTE_TAG
FROM ubuntu:18.04 AS epics

# Set EPICS environment variables
ENV PATH=${PATH}:/opt/epics/base/bin/linux-x86_64:/opt/epics/synApps/support/utils:/opt/epics/extensions/bin/linux-x86_64
ENV DEBIAN_FRONTEND=noninteractive

# Run some updates, install EPICS dependencies, make an epics directory
RUN apt-get update && apt-get install -y \
    autoconf \
    build-essential \
    cmake \
    git \
    gobject-introspection \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libav \
    gstreamer1.0-doc \
    gstreamer1.0-tools \
    gstreamer1.0-x \
    gstreamer1.0-alsa \
    gstreamer1.0-gl \
    gstreamer1.0-gtk3 \
    gstreamer1.0-qt5 \
    gstreamer1.0-pulseaudio \
    gtk-doc-tools \
    iputils-ping \
    intltool \
    libgirepository1.0-dev \
    libglib2.0-dev \
    libglibmm-2.4-dev \
    libgstreamer1.0-0 \
    libgstreamer-plugins-base1.0-dev \
    libgtk-3-dev \
    libnotify-dev \
    libreadline-dev \
    libtool \
    libusb-dev \
    libusb-1.0-0 \
    libusb-1.0-0-dev \
    libx11-dev \
    libxext-dev \
    libxml2-dev \
    net-tools \
    pkg-config \
    python3 \
    python3-pip \
    python3-setuptools \
    python3-wheel \
    ninja-build \
    re2c \
    screen \
    tzdata \
    usbutils \
    vim \
    wget && \
    mkdir -p /opt/epics

# Install procServ to run the IOC in the background with telnet connection
WORKDIR /opt
RUN wget https://github.com/ralphlange/procServ/releases/download/v2.8.0/procServ-2.8.0.tar.gz && \
    tar xvf procServ-2.8.0.tar.gz
WORKDIR /opt/procServ-2.8.0
RUN sh configure --enable-access-from-anywhere && \
    make && make install && \
    cd ..; rm -rf procServ-2.8.0*

# Compile EPICS base
WORKDIR /opt/epics
RUN wget https://epics.anl.gov/download/base/base-3.15.6.tar.gz && \
    tar xvzf base-3.15.6.tar.gz && \
    ln -sf base-3.15.6 base
WORKDIR /opt/epics/base
RUN make clean && make -j
WORKDIR /opt/epics

ARG SIGRAY_GID=1000
RUN addgroup --gid $SIGRAY_GID sigray
RUN adduser -u $SIGRAY_GID --disabled-password --gecos "" --force-badname --ingroup sigray sigray

FROM epics as aravis-base

# Compile synApps from version-pinned file
COPY assemble_synapps.sh /opt/epics
RUN /bin/bash assemble_synapps.sh
WORKDIR /opt/epics/synApps/support
RUN make clean && make -j

# Compile aravis library - Aravis 0.7.2 is stable
WORKDIR /usr/local
RUN git clone --branch 0.8.30 https://github.com/AravisProject/aravis.git && \
    pip3 install meson 
WORKDIR aravis
RUN meson build
WORKDIR build
RUN ninja && \
    ninja install && \
    ldconfig

# Get GenICam & Aravis IOCs from Github
WORKDIR /opt/epics/synApps/support/areaDetector-master
RUN git clone https://github.com/areaDetector/ADGenICam.git && \
    git clone https://github.com/areaDetector/ADAravis.git

# Edit areaDetector-master/configure files
RUN sed -i 's:.*ARAVIS_INCLUDE.*:ARAVIS_INCLUDE  = /usr/local/include/aravis-0.8:' configure/CONFIG_SITE.local && \
    sed -i 's:.*GLIB_INCLUDE.*:GLIB_INCLUDE = /usr/include/glib-2.0 /usr/include/glib-2.0/glib /usr/lib/x86_64-linux-gnu/glib-2.0/include:' configure/CONFIG_SITE.local && \
    sed -i 's:.*glib-2.0_DIR.*:glib-2.0_DIR = /usr/lib/x86_64-linux-gnu:' configure/CONFIG_SITE.local && \
    sed -i 's:.*ADGENICAM.*:ADGENICAM=$(AREA_DETECTOR)/ADGenICam:' configure/RELEASE.local && \
    sed -i 's:.*ADARAVIS.*:ADARAVIS=$(AREA_DETECTOR)/ADAravis:' configure/RELEASE.local && \
    sed -i 's:.*ADSIMDETECTOR.*:#ADSIMDETECTOR=$(AREA_DETECTOR)/ADSimDetector:' configure/RELEASE.local && \
    # Edit Makefile to have correct architecture
    sed -i 's:ARCH = linux-x86_64-ub18:ARCH = linux-x86_64:' ADAravis/iocs/aravisIOC/iocBoot/iocAravis/Makefile && \
    make clean && make -j

# Edit things in GenICam directory
WORKDIR /opt/epics/synApps/support/areaDetector-master/ADGenICam


FROM sigray/aravis:$REMOTE_TAG-base AS aravis-variation

ARG EPICS_CA_SERVER_PORT
EXPOSE $EPICS_CA_SERVER_PORT
ENV EPICS_CA_SERVER_PORT=$EPICS_CA_SERVER_PORT

ARG DETECTOR_NAME
ENV DETECTOR_NAME=$DETECTOR_NAME
ENV XML_FILE=xml/$DETECTOR_NAME.xml

# RUN /usr/local/bin/arv-tool-0.8 -a $DETECTOR_IP genicam > $XML_FILE
COPY $DETECTOR_NAME.xml $XML_FILE

RUN sed -i 's:genicam_lines = open.*:genicam_lines = open(args[0], encoding="utf-8").readlines():' scripts/makeDb.py && \
    sed -i 's:genicam_lines = open.*:genicam_lines = open(args[0], encoding="utf-8").readlines():' scripts/makeAdl.py && \
    sed -i 's|.*"Integer", "IntConverter", "IntSwissKnife".*|    if node.nodeName in \["Integer", "IntConverter", "IntSwissKnife", "IntReg"\]:|' scripts/makeDb.py && \
    ./addCamera.sh $DETECTOR_NAME

# Edit ADAravis.cpp & st.cmd files in ADAravis directory
ARG checkpt
WORKDIR ../ADAravis/

# Edit ADAravis driver to use packet size of 9000 (jumbo size)
# Not using jumbo size seemed to make it unable to acquire images
# RUN sed -i '425 s:.://&:' aravisApp/src/ADAravis.cpp && \ 
RUN sed -i 's:.*arv_gv_device_set_packet_size.*:	arv_gv_device_set_packet_size(ARV_GV_DEVICE(this->device), 9000, NULL);:' aravisApp/src/ADAravis.cpp

# Change the names and IP addresses in st.cmd
RUN make clean && make -j
WORKDIR iocs/aravisIOC/iocBoot/iocAravis/

# Make st.cmd use runtime environment variables to start the IOC
RUN mv st.cmd.manta_G507C st.cmd && \
    rm -rf st.cmd.*_* && \ 
    sed -i 's/epicsEnvSet("PREFIX", "13ARV1:")/epicsEnvSet("PREFIX", "${IOC_PREFIX}:")/' st.cmd.base && \
    sed -i 's/epicsEnvSet("PORT",   "ARV1")/epicsEnvSet("PORT", "${PORT_NAME}")/' st.cmd.base && \
    sed -i 's:epicsEnvSet("CAMERA_NAME".*:epicsEnvSet("CAMERA_NAME", ${DETECTOR_IP}):' st.cmd && \
    sed -i 's/"XSIZE",  "2464"/"XSIZE", "4096"/g' st.cmd && \
    sed -i 's/"YSIZE",  "2056"/"YSIZE", "4096"/g' st.cmd && \
    sed -i 's/"NELEMENTS", "15197952"/"NELEMENTS", "50331648"/g' st.cmd && \
    sed -i 's:epicsEnvSet("GENICAM_DB_FILE".*:epicsEnvSet("GENICAM_DB_FILE", "$(ADGENICAM)/GenICamApp/Db/${DETECTOR_NAME}.template"):' st.cmd

# Allow user sigray to access the IOC
RUN chown -R sigray:sigray /opt/epics/synApps/support/areaDetector-master/ADAravis && \
    chown -R sigray:sigray /opt/epics/synApps/support/areaDetector-master/ADGenICam

# Add (optional) system-specific attributes and structures files for HDF5 layout
ARG HDF5_XML_PREFIX=""
COPY ${HDF5_XML_PREFIX}_Attributes.xml* /opt/epics
COPY ${HDF5_XML_PREFIX}_Structure.xml* /opt/epics

USER sigray