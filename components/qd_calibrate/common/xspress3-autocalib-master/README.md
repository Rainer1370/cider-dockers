# xspress3-autocalib
Autocalibration server / client for Xspress3 and Xspress 3 mini.

## About
Serves up a web application for acquiring scope mode data, testing and calibrating
Quantum Detector's product line of [Xspress 3](https://quantumdetectors.com/n/products/xspress-3) and [Xspress 3 mini](https://quantumdetectors.com/n/products/xspress-3-mini).

## Design


## Requirements

- Centos 7


## Usage

If QD repo is already added:

```bash
sudo yum install xspress3-autocalib
```


If you haven't added the qd repository, then you need to do some other stuff first:

Open a terminal and type:

```bash
sudo yum install –y epel-release
```

Then add the Quantum Detectors repository by creating the following file qd.repo as per:

```bash
touch /etc/yum.repos.d/qd.repo
vi /etc/yum.repos.d/qd.repo
```

and add the following content:

```bash
[qd-remote]
gpgcheck=1
enabled=1
name=QD Repository
baseurl=http://quantumdetectors.com/rpm/el7/x86_64
```
do ":wq" to write and quit.

Import the GPG key by typing the following command:

```bash
sudo rpm --import http://quantumdetectors.com/rpm/el7/RPM-GPG-KEY-qd
```

Update the Yum cache and install the required packages:

```bash
sudo yum update
sudo yum install –y xspress3-autocalib epics-xspress3 epics-edm
```

From a terminal run

```bash
xspress3-autocalib
```

open a browser and go to localhost:5000.
