define(['backbone'], function(Backbone){

  	return Backbone.Model.extend({
	    urlRoot: '/server/status',
	                   
	    initialize: function(options) {
	      	this.bind('sync', this.poll, this)
	      	this.bind('error', this.poll, this)
	      	this.refresh_thread = null
	      	this.running = true
	    },
	      
	    stop: function() {
	      	clearTimeout(this.refresh_thread)
	      	this.running = false
	    },
	                                           
	    poll: function() {
	      	clearTimeout(this.refresh_thread)
	      	if (this.running) var refresh = true
	        if (refresh) this.refresh_thread = setTimeout(this.fetch.bind(this), 5000)
	    },
  	})
       
})