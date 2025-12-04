define(['backbone', 'marionette', 'underscore', 'jquery',
    'views/modalregion',
    'views/server',
    'views/mca',
    'views/scope',
    'views/calibration',
    'models/generation',
    'views/modal',
    'views/calibrate',
    'views/testing'
        ],
function(Backbone, Marionette, _, $,
    ModalRegion, ServerView, MCAView, ScopeView, CalibrationView,
    Generation, ModalView, AutoCalibrate, TestingView
    ) {

    window.app = new Marionette.Application()

    // Base url for the api
    app.apiurl = '/api'


    // Allow us to set a global base url for the API
    var oldSync = Backbone.sync;
    Backbone.sync = function(method, model, options) {
        var url = _.isFunction(model.url) ? model.url() : model.url;

        if (url) {
            options = options || {};
            options.url = app.apiurl+url
        }
        
        return oldSync.call(this, method, model, options);
    }



    app.addRegions({
        rauto: '#auto',
        rcalib: '#calib',
        rscope: '#scope',
        rmca: '#mca',
        rtest: '#test',
        rfitting: '.fitting',
        rfooter: 'footer',
        rbuttons: 'header',
        dialog: ModalRegion,
    })
    

    app.addInitializer(function(options){ 
        $('.adv').click(function() {
            $('.main').toggleClass('simple')
            app.trigger('advance:mode', $('.main').hasClass('simple'))
        })
    })    


    var loading = Marionette.ItemView.extend({
        template: _.template(''),
        className: 'loading'
    })



    app.addInitializer(function(options){ 
        app.generation = new Generation()

        this.serverview = new ServerView()
        this.rfitting.show(this.serverview)

        // app.ready = app.generation.fetch()
        app.ready = $.Deferred()

        this.rauto.show(new loading())
        $.when(app.ready).done(app.show.bind(app))

    })



    app.show = function() {
        this.rscope.show(new ScopeView({ server: this.serverview }))

        this.calibconfig = new CalibrationView({ server: this.serverview })
        this.rcalib.show(this.calibconfig)

        this.mcaview = new MCAView({ server: this.serverview, calibconfig: this.calibconfig })
        this.rmca.show(this.mcaview)

        this.autoview = new AutoCalibrate({ calibconfig: this.calibconfig, mcaview: this.mcaview, server: this.serverview })
        this.rauto.show(this.autoview)

        this.testview = new TestingView({ calibconfig: this.calibconfig, server: this.serverview })
        this.rtest.show(this.testview)
    }

    
    app.status = function(options) {
        this.rfooter.$el.find('p.r').html(options.message)

        if (this.status_timeout) clearTimeout(this.status_timeout)
        if (options.timeout) {
            var self = this
            this.status_timeout = setTimeout(function() {
                self.rfooter.$el.find('p.r').html('')
            }, options.timeout)
        }
    },
    
    
    /*
     Shortcut to navigate
    */
    app.navigate = function(route,  options){
        options || (options = {});
        Backbone.history.navigate(route, options);
    }
    

    
    
    /*
     Log message to console
    */
    app.log = function() {
        console.log.apply(console, arguments)
    }
    
    
    /* 
      Show an alert message at the top of the page and highlight
    */
    app.alert = function(options) {
        if (options && options.persist) {
            app.content.$el.find('.content .'+options.persist).remove()
        }
            
        app.content.$el.find('.content').prepend(new utils.alert(options).render().$el)
    }

    app.popup = function(options) {
        app.dialog.show(new ModalView({ 
            title: options.title,
            message: options.message,
        }))
    }

    app.dismiss = function() {
        if (app.dialog.currentView) app.dialog.currentView.closeDialog()
    }
    
    
    
    /*
     Check screen width
    */
    app.mobile = function() {
        return $(window).width() <= 600
    }
    
    
    
    /*
     Single Event for window scrolling
    */
    $(window).scroll(_.debounce(function() {
        app.trigger('window:scroll')
    }, 10))
    
    


    // var connection = new WebSocket('ws://'+window.location.host+'/api/server');

    // connection.onopen = function(){
    //    console.log('Connection open!');
    // }

    // connection.onclose = function(){
    //    console.log('Connection closed');
    // }

    // connection.onerror = function(error){
    //    console.log('Error detected: ' + error);
    // }

    // connection.onmessage = function(e){
    //    var server_message = e.data;
    //    console.log('from websocket', server_message);
    // }

    // connection.send('moooo');





       
    return app
  
})