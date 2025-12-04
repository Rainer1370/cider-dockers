define(['marionette',
    'views/localreport'
        ],
function(Marionette, LocalReportView
    ) {

    window.app = new Marionette.Application()

    app.addRegions({
        rmain: '.tabs',
        rfooter: 'footer',
    })


    app.addInitializer(function(options){ 
        this.rmain.show(new LocalReportView())
    })


    app.status = function(options) {
        this.rfooter.$el.find('p.r').html(options.message)

        if (this.status_timeout) clearTimeout(this.status_timeout)
        if (options.timeout) {
            var self = this
            this.status_timeout = setTimeout(function() {
                self.rfooter.$el.find('p.r').html('')
            }, options.timeout)
        }
    }
       
    return app
  
})