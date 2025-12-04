┌──(root@sgcore01)-[~]
└─# cat /root/CRONTAB_SCRIPTS/netconfig_commitdb.sh
#!/bin/bash
pushd /home/source_testing_common_code
/usr/bin/git status
/usr/bin/git add --all
/usr/bin/git commit -m 'auto commit cronjob@$HOSTNAME'
#/usr/bin/git push
popd

┌──(root@sgcore01)-[~]
└─# crontab -l
0 0 * * *  /home/sigray/shared_source/commit_code.sh


