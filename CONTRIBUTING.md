## Submitting changes
First, set up your environment by following the instructions in the [README.md](README.md).

Before you start coding, make a new branch for your changes.
```bash
git fetch origin
git checkout -b jira-ticket-branch-purpose origin/master
```
- The branch name should start with your Jira ticket (e.g. CS-1-migrate-compose)
- Include tests that cover your code changes. Run tests as described below.
- If you made major formatting changes, make git blame ignore them by adding them to [.git-blame-ignore-revs](.git-blame-ignore-revs) 
- TODOs that should be addressed in future changes should contain the Jira ticket that will resolve that TODO
- When you're done, push your commits to and open a pull request on Bitbucket. Make sure to include your Jira ticket in the title.

```commandline
git push origin my-new-branch
```

In PyCharm, you should also [set your hard wrap to 88 columns](https://www.jetbrains.com/help/pycharm/code-style-sql-code.html#:~:text=To%20configure%20the%20line%20length,wrap%20at%20N%20columns%20field.) to match our linters.

---

## Running Tests

Run the test suite with pytest:
```bash
pytest tests
```

### Local Linting
The poetry environment installed during setup already includes the necessary dependencies for linting.
Our formatters should fix the majority of the linter issues, and if you use PyCharm, this repository already includes 
file watchers to autoformat the code. If you don't, you can run the following command to format the code:

```bash
make format-inplace [FILEPATH]
````

If the `FILEPATH` is not specified, the formatters will run on all files.

If you want to view the changes that will be made before running the formatters, you can run the following command:

```bash
make format [FILEPATH]
```

To run the linters, use the following command:

```bash
make linters [FILEPATH] 
```

If you want to check for any remaining TODOs, run:
```commandline
make todo
```

## Developing a Release
At the start of a release you'll want to tag `<version_number>_<text>` on the starting commit on the `master` branch.
Where `<version_number>` follows the `MAJOR.MINOR.PATCH` format (e.g. `1.0.0`) and the `<text>` can be `_start` or `_alpha` for example.
Once you have completed the release you should tag the final commit with `<version_number>_release`. This will
allow us to create builds for the current version during development and for the final release.

For more information on versioning, see the [Versioning Workflow](https://docs.google.com/document/d/1XIYZNne_eVtyP5ZzG8eFeQmSRy87G0wzIjWkUkKsVfQ/edit?pli=1&tab=t.0) document.

--

# Creating New Components
## Generate template files
If you are interested in adding a new component to CIDER, you can use the 
Component Creator in the GUI to generate the skeleton file structure for the 
new component. You will still need to implement its logic and functionality manually.

Open the GUI, navigate to the "Component Creator" tab, and fill in the required fields.
![component_creator.png](docs/images/component_creator.png)

Then click Create to generate the file. Check git diff to see what files were created.

## Set up boot-time scripts
If the device requires certain things to be run at boot time, modify the component's 
`service.sh`. If not, delete the file.

If it's a USB device, and it has a unique vendor ID, as in all devices of this model 
will have the same vendor ID, you can define its USB rules in <name>.rules. You'll
also have to modify service.sh to copy the rules file to the right place. Check
tucsen's `service.sh` for an example.

If it's not a USB device, or if its vendor ID is too generic, and so a new USB
rule is required for each device, delete the .rules file. 

## Get the docker container working
Make changes required to get the docker container to be able to perform its purpose.

- Add online dependencies either as a submodule (if it's part of the Sigray Bitbucket workspace) or to sigray_base's docker image
- Get it to build successfully by modifying its Dockerfile and its build arguments in the component's compose.yml
- Get it to run successfully by modifying its start script and its run-time arguments in the component's compose.yml
- Add any used environment variables to its environment section in the component's compose.yml

If you're having issues building and require a dev container to debug it, modify your machine's sigray_base in compose.yml:
```yaml
  sigray-base:
    tty: true
    stdin_open: true
    container_name: sigray_base
    extends:
      file: ../../../components/sigray_base/compose.yml
      service: sigray-base
```

This will allow you to run sigray-base as a container, so that you can run commands manually.