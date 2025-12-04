# Install CIDER
To install CIDER, run the `Cider_setup.sh` script from this folder.

# Install Docker
If you're missing docker, run the following.

```bash
sudo rpm -i docker-ce-*.rpm containerd.io-*.rpm
sudo systemctl start docker
sudo usermod -aG docker $USER
sudo usermod -aG docker sigray
newgrp docker
docker --version
```

Then, re-run the CIDER setup script.

# Update Docker Compose
If your version of CIDER is having issues with the docker compose definitions,
you may have to update docker compose.

```bash
compose_path=$(rqm -ql docker-compose-plugin | grep -v "doc/" | grep -v "licenses" | head -n 1)
mv $compose_path $compose_path.backup
cp docker-compose $compose_path
docker compose version
```

This should return the included version of docker compose: v2.27.0.

Then, re-run the CIDER setup script.